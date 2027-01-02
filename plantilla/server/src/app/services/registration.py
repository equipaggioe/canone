"""Register an account: its code, its authenticator and its role."""

import hmac
from datetime import timedelta
from http import HTTPStatus
from uuid import UUID, uuid4

import sqlalchemy as sa
from fastapi import HTTPException
from fastapi.exceptions import RequestValidationError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app import methods
from app.config import settings
from app.enums import EventLevel, Method, Role
from app.errors import (
    ADDRESS_HELD,
    INVALID_CODE,
    PASSWORD_BLOCKED,
    USER_VERIFICATION_REQUIRED,
    AppError,
)
from app.models.account.account import Account
from app.models.account.division import Division
from app.models.account.password import Password
from app.models.account.tenant import Tenant
from app.schemas.auth import (
    Acceptance,
    FirstAuthenticator,
    Founding,
    Identifier,
    Join,
    JoinCode,
    OpenJoin,
    Registration,
)
from app.services import (
    attestation,
    authenticators,
    codes,
    divisions,
    events,
    held_addresses,
    invitations,
    limits,
    passwords,
    roles,
    scope,
    sms,
    tenants,
)
from app.services.attestation import Created
from app.services.limits import Rule
from app.services.sessions import Client

PURPOSE = "register"
JOIN = "join"
FOUND = "found"
CONFLICTS = 10
CONFLICT_WINDOW = timedelta(minutes=15)
BLOCK = timedelta(minutes=30)
# Two registrations with the setup code wait for each other, so only
# one becomes the first superadmin.
SETUP_LOCK = 1


def block_key(client: Client) -> str:
    """Name the block of the registration of an IP."""
    return f"register:{client.ip_address}"


async def check_open(client: Client) -> None:
    """Answer 429 to an IP blocked by its 409 answers."""
    await limits.check_block(block_key(client), "Too many registrations of existing accounts")


async def check_new(
    session: AsyncSession, identifier: Identifier, client: Client, tenant_id: UUID | None = None
) -> None:
    """Answer 409 if the account exists, or its address is held.

    In the tenant, or without a tenant; one without a tenant, in any
    (tenants.contested). The tenth 409 to an IP in 15 minutes blocks it
    30 minutes.
    """
    column = (
        Account.email == identifier.email
        if identifier.email
        else Account.phone == identifier.phone
    )
    taken = tenants.contested(tenant_id, column)
    async with scope.crossing(session):
        found = await session.scalar(sa.select(Account.id).where(taken).limit(1))
    if found is None and not await held_addresses.held(session, tenant_id, identifier.address):
        return
    rule = Rule(f"register:conflict:{client.ip_address}", CONFLICTS, CONFLICT_WINDOW, "")
    if await limits.hit(rule):
        await limits.block(block_key(client), BLOCK)
    if found is None:
        raise AppError(ADDRESS_HELD)
    raise HTTPException(HTTPStatus.CONFLICT, "The account exists")


async def deliver(
    purpose: str, identifier: Identifier, client: Client, context: tuple[str, str, str]
) -> UUID:
    """Send the code of a new address: context is key, language, host.

    host is the web where the code is written.
    """
    name, language, host = context
    if identifier.email is not None:
        await limits.take(client, *codes.email_rules(identifier.email))
        code = await codes.issue(purpose, name)
        return await codes.send_email(identifier.email, code, language)
    assert identifier.phone is not None
    await limits.take(client, *codes.sms_rules(identifier.phone))
    code = await codes.issue(purpose, name)
    text = codes.sms_text(code, language, host, client.piece)
    return await codes.send_sms(identifier.phone, text)


async def send_code(
    session: AsyncSession, identifier: Identifier, client: Client, language: str, host: str
) -> UUID:
    """Send the code of a new account to its email or its phone.

    host is the web where the code is written.
    """
    await check_open(client)
    await check_new(session, identifier, client)
    return await deliver(PURPOSE, identifier, client, (identifier.address, language, host))


def joining(body: JoinCode) -> str:
    """Name the code of one who joins: the link and the address."""
    return f"{body.tenant_id}:{body.division_id}:{body.address}"


async def linked(
    session: AsyncSession, tenant_id: UUID, division_id: UUID | None
) -> tuple[Tenant, Division | None]:
    """Return the tenant and the division a link names, or a 404.

    One that does not exist, or is disabled, takes no one.
    """
    tenant = await tenants.joinable(session, tenant_id)
    if division_id is None:
        return tenant, None
    return tenant, await divisions.joinable(session, tenant_id, division_id)


async def send_join_code(
    session: AsyncSession, body: JoinCode, client: Client, language: str, host: str
) -> UUID:
    """Send the code of one who joins by a link (linked)."""
    await check_open(client)
    await linked(session, body.tenant_id, body.division_id)
    await check_new(session, body, client, body.tenant_id)
    return await deliver(JOIN, body, client, (joining(body), language, host))


async def send_found_code(
    session: AsyncSession, identifier: Identifier, client: Client, language: str, host: str
) -> UUID:
    """Send the code of one who founds a tenant.

    The tenant does not exist yet, so only the address of an account
    without a tenant is taken (tenants.contested): whoever has an
    account in a tenant founds another one.
    """
    await check_open(client)
    await check_new(session, identifier, client, uuid4())
    return await deliver(FOUND, identifier, client, (identifier.address, language, host))


async def setup_pending(session: AsyncSession) -> bool:
    """Return whether the setup code still registers a superadmin.

    It does while the database has none.
    """
    async with scope.untenanted(session):
        query = sa.select(sa.exists().where(Account.role == Role.SUPERADMIN))
        taken = await session.scalar(query)
    return not taken


def check_setup(pending: bool, setup_code: str) -> None:
    """Answer 403 to a setup code the registration would not take.

    It takes the code of the deployment while there is no superadmin.
    """
    if not pending or not hmac.compare_digest(setup_code.encode(), settings.setup_code.encode()):
        raise HTTPException(HTTPStatus.FORBIDDEN, "The setup code is not accepted")


async def role(session: AsyncSession, setup_code: str | None) -> Role:
    """Return the role of a new account.

    The setup code makes a superadmin while there is none.
    """
    if setup_code is None:
        return Role.USER
    await session.execute(sa.select(sa.func.pg_advisory_xact_lock(SETUP_LOCK)))
    check_setup(await setup_pending(session), setup_code)
    return Role.SUPERADMIN


def check_offered(body: FirstAuthenticator, phone: str | None, role: Role) -> None:
    """Answer 422 to an authenticator the product does not offer.

    Without one, the account signs in with the code to its phone, where
    the product offers it. One the role has not is 403.
    """
    if body.credential is not None:
        offered, field = Method.PASSKEY, "credential"
    elif body.password is not None:
        offered, field = Method.PASSWORD, "password"
    else:
        offered, field = Method.SMS, ""
    if offered in methods.METHODS and (offered != Method.SMS or phone is not None):
        authenticators.refuse(role, offered)
        return
    location = ("body", field) if field else ("body",)
    message = f"The product takes no {offered}" if field else "send a passkey or a password"
    raise RequestValidationError([{"loc": location, "msg": message, "type": "value_error"}])


async def bring(session: AsyncSession, body: FirstAuthenticator, client: Client) -> Created | None:
    """Check the authenticator that came; return its passkey, if one."""
    if body.credential is not None:
        return await attestation.create(session, body.credential, client)
    if body.password is not None and passwords.blocked(body.password):
        raise AppError(PASSWORD_BLOCKED)
    return None


async def register(
    session: AsyncSession, body: Registration, client: Client, language: str
) -> Account:
    """Create an account with its verified address and authenticator.

    Each authenticator only if the product offers it. The passkey is
    checked first: a failed ceremony leaves the code. The first
    superadmin brings the setup code instead of the code, and its
    address stays unverified. Where the registration is closed, only
    that superadmin registers.
    """
    await check_open(client)
    if body.code is not None and not methods.OPEN_REGISTRATION:
        raise HTTPException(HTTPStatus.FORBIDDEN, "A superadmin creates each account")
    check_offered(body, body.phone, Role.USER if body.setup_code is None else Role.SUPERADMIN)
    created = await bring(session, body, client)
    if body.code is not None and not await codes.take(PURPOSE, body.address, body.code):
        raise AppError(INVALID_CODE)
    await check_new(session, body, client)
    account_role = await role(session, body.setup_code)
    if account_role == Role.SUPERADMIN and created is not None and not created.user_verified:
        raise AppError(USER_VERIFICATION_REQUIRED)
    await scope.tenant(session, None)
    account = Account(email=body.email, phone=body.phone, role=account_role, language=language)
    if created is not None:
        account.user_handle = created.user_handle
    session.add(account)
    await session.flush()
    session.add(
        events.event(
            "user_created",
            EventLevel.WARN,
            actor_id=account.id,
            actor_label=body.address,
            target_type="account",
            target_id=str(account.id),
            ip_address=client.ip_address,
            user_agent=client.user_agent,
            details=events.changes("account", {"identifier": body.address, "role": account_role}),
        )
    )
    await equip(session, account, body, (created, client))
    return account


async def equip(
    session: AsyncSession,
    account: Account,
    body: FirstAuthenticator,
    context: tuple[Created | None, Client],
) -> None:
    """Give a new account its phone and its first authenticator."""
    created, client = context
    if account.phone is not None:
        sms.bind(session, account)
    if created is not None and body.passkey_name is not None:
        attestation.keep(session, account, created, body.passkey_name, uuid4(), client)
    if body.password is not None:
        digest = await run_in_threadpool(passwords.hash_password, body.password)
        session.add(Password(account_id=account.id, hash=digest))
        passwords.changed(session, account, client)


def open_roles(division: Division | None) -> list[Role]:
    """Return the roles that join by a link without an approval.

    By the link of a division, only if it opened it.
    """
    if division is not None and not division.open_join:
        return []
    division_id = division.id if division is not None else None
    return [role for role in Role if role in methods.OPEN_ROLES and roles.fits(role, division_id)]


async def join(
    session: AsyncSession, body: Join | OpenJoin, client: Client, language: str
) -> Account:
    """Create the account of one who joins a tenant by its link.

    It waits for the approval of the tenant, with the role user: whoever
    approves gives the role. One of OPEN_ROLES is born approved, with
    it. The link of a division leaves it in that division. The passkey
    is checked first.
    """
    given = body.role if isinstance(body, OpenJoin) else None
    account_role = given or Role.USER
    await check_open(client)
    tenant, division = await linked(session, body.tenant_id, body.division_id)
    if not roles.fits(account_role, body.division_id):
        error = {
            "loc": ("body", "role"),
            "msg": "The role is not of this link",
            "type": "value_error",
        }
        raise RequestValidationError([error])
    if given is not None and given not in open_roles(division):
        raise HTTPException(HTTPStatus.FORBIDDEN, "The division approves whoever joins")
    check_offered(body, body.phone, account_role)
    created = await bring(session, body, client)
    if not await codes.take(JOIN, joining(body), body.code):
        raise AppError(INVALID_CODE)
    await check_new(session, body, client, tenant.id)
    # postgres.md: the account is of the tenant of its link.
    await scope.tenant(session, tenant.id)
    account = Account(
        tenant_id=tenant.id,
        division_id=body.division_id,
        email=body.email,
        phone=body.phone,
        role=account_role,
        language=language,
    )
    if created is not None:
        account.user_handle = created.user_handle
    session.add(account)
    await session.flush()
    if given is None:
        # The ORM takes a null as no value, and writes the default.
        account.approved_at = None
    details = events.changes("account", {"identifier": body.address, "role": account_role})
    within = str(body.division_id) if body.division_id is not None else None
    session.add(
        events.event(
            "user_created",
            EventLevel.WARN,
            actor_id=account.id,
            actor_label=body.address,
            target_type="account",
            target_id=str(account.id),
            ip_address=client.ip_address,
            user_agent=client.user_agent,
            details={**details, "tenant": str(tenant.id), "division": within},
        )
    )
    await equip(session, account, body, (created, client))
    await methods.joined(session, account, body.data)
    return account


async def found(session: AsyncSession, body: Founding, client: Client, language: str) -> Account:
    """Create a tenant and the account of whoever founds it.

    The account has FOUNDER_ROLE and is born approved: it signs in at
    once. The passkey is checked first.
    """
    founder = methods.FOUNDER_ROLE
    # main.py mounts the routes only with a founder role.
    assert founder is not None
    await check_open(client)
    check_offered(body, body.phone, founder)
    created = await bring(session, body, client)
    if not await codes.take(FOUND, body.address, body.code):
        raise AppError(INVALID_CODE)
    tenant = Tenant(id=uuid4(), name=body.name)
    await check_new(session, body, client, tenant.id)
    session.add(tenant)
    await session.flush()
    # postgres.md: the account is of the tenant it founds.
    await scope.tenant(session, tenant.id)
    account = Account(
        tenant_id=tenant.id,
        email=body.email,
        phone=body.phone,
        role=founder,
        language=language,
    )
    if created is not None:
        account.user_handle = created.user_handle
    session.add(account)
    await session.flush()
    details = events.changes("account", {"identifier": body.address, "role": founder})
    session.add(
        events.event(
            "user_created",
            EventLevel.WARN,
            actor_id=account.id,
            actor_label=body.address,
            target_type="account",
            target_id=str(account.id),
            ip_address=client.ip_address,
            user_agent=client.user_agent,
            details={**details, "tenant": str(tenant.id), "founded": True},
        )
    )
    await equip(session, account, body, (created, client))
    await methods.founded(session, account, body.data)
    return account


async def accept(
    session: AsyncSession, body: Acceptance, client: Client, language: str
) -> Account:
    """Create the account that an invitation describes, and spend it.

    Its link proves the address, and whoever sent it approved it. The
    passkey is checked first: a failed ceremony is no wrong answer.
    """
    found, _, _ = await invitations.opened(session, body.token)
    check_offered(body, found.phone, found.role)
    created = await bring(session, body, client)
    if found.role == Role.SUPERADMIN and created is not None and not created.user_verified:
        raise AppError(USER_VERIFICATION_REQUIRED)
    data = methods.InviteData.model_validate(found.data)
    if not methods.matches(data, body.data):
        raise await invitations.fail(session, found, client)
    await invitations.check_free(session, found.tenant_id, found.email, found.phone)
    # postgres.md: the account is of the tenant that invited it.
    await scope.tenant(session, found.tenant_id)
    account = Account(
        tenant_id=found.tenant_id,
        division_id=found.division_id,
        email=found.email,
        phone=found.phone,
        role=found.role,
        language=language,
    )
    if created is not None:
        account.user_handle = created.user_handle
    session.add(account)
    await session.delete(found)
    await session.flush()
    address = found.email or found.phone
    session.add(
        events.event(
            "user_created",
            EventLevel.WARN,
            actor_id=account.id,
            actor_label=address,
            target_type="account",
            target_id=str(account.id),
            ip_address=client.ip_address,
            user_agent=client.user_agent,
            details={
                **events.changes("account", {"identifier": address, "role": found.role}),
                "tenant": str(found.tenant_id) if found.tenant_id is not None else None,
                "division": str(found.division_id) if found.division_id is not None else None,
                "invitation": str(found.id),
            },
        )
    )
    await equip(session, account, body, (created, client))
    await methods.accepted(session, account, data)
    return account
