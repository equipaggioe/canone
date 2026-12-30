"""What a superadmin does to other accounts, and a role to its tenant's.

Each action leaves authz_admin, besides the event of what it changed.
"""

from datetime import UTC, datetime
from http import HTTPStatus
from uuid import UUID

import sqlalchemy as sa
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.enums import Address, EventLevel, Permission, Role
from app.models.account.account import Account
from app.models.account.account_session import AccountSession
from app.models.account.held_address import HeldAddress
from app.models.account.passkey import Passkey
from app.models.account.password import Password
from app.models.account.recovery import Recovery
from app.models.account.recovery_address import RecoveryAddress
from app.models.account.recovery_code import RecoveryCode
from app.models.event.event_log import EventLog
from app.schemas.accounts import AccountCreate, AccountFilter
from app.schemas.held_addresses import HeldSearch
from app.services import (
    account,
    cleanup,
    events,
    held_addresses,
    notices,
    recovery,
    roles,
    sessions,
    sms,
    tenants,
)
from app.services.sessions import Client, Principal

# What a disabled account loses: its authenticators, and what recovers.
LOST = (Passkey, Password, RecoveryCode, Recovery, RecoveryAddress)


def admin_event(
    session: AsyncSession,
    principal: Principal,
    client: Client,
    what: str,
    target: tuple[str, str | None],
) -> None:
    """Log an action of a superadmin, with what it did."""
    session.add(
        events.event(
            "authz_admin",
            EventLevel.WARN,
            actor_id=principal.account.id,
            target_type=target[0],
            target_id=target[1],
            ip_address=client.ip_address,
            user_agent=client.user_agent,
            details={"event": what},
        )
    )


def changed(
    action: str, level: EventLevel, principal: Principal, client: Client, target: Account
) -> EventLog:
    """Build the event of an account that a superadmin changed."""
    return events.event(
        action,
        level,
        actor_id=principal.account.id,
        target_type="account",
        target_id=str(target.id),
        ip_address=client.ip_address,
        user_agent=client.user_agent,
    )


def tenant_of(principal: Principal, tenant_id: UUID | None) -> UUID | None:
    """Return the tenant whose accounts a caller lists, if any.

    The superadmin lists any; the account of a tenant, only its own:
    asking for another is a 403.
    """
    actor = principal.account
    if actor.role == Role.SUPERADMIN:
        return tenant_id
    if tenant_id is not None and tenant_id != actor.tenant_id:
        raise HTTPException(HTTPStatus.FORBIDDEN, "The account lists only its tenant")
    return actor.tenant_id


def division_of(principal: Principal, division_id: UUID | None) -> UUID | None:
    """Return the division whose accounts a caller lists, if any.

    Whoever is of a division lists only it: asking for another is a 403.
    """
    own = principal.account.division_id
    if own is not None and division_id not in {None, own}:
        raise HTTPException(HTTPStatus.FORBIDDEN, "The account lists only its division")
    return own or division_id


async def listing(
    session: AsyncSession,
    filters: AccountFilter,
    within: tuple[UUID | None, UUID | None],
    after: tuple[datetime, UUID] | None,
) -> list[Account]:
    """Return a page of the accounts, oldest first, by address.

    Within a tenant and a division, if one came, and only those that
    wait if asked.
    """
    tenant_id, division_id = within
    query = sa.select(Account).where(Account.erased_at.is_(None))
    if filters.email is not None:
        query = query.where(Account.email == filters.email)
    if filters.phone is not None:
        query = query.where(Account.phone == filters.phone)
    if tenant_id is not None:
        query = query.where(Account.tenant_id == tenant_id)
    if division_id is not None:
        query = query.where(Account.division_id == division_id)
    if filters.pending:
        query = query.where(Account.approved_at.is_(None))
    if after is not None:
        query = query.where(sa.tuple_(Account.created_at, Account.id) > sa.tuple_(*after))
    query = query.order_by(Account.created_at, Account.id).limit(filters.page_size)
    return list(await session.scalars(query))


async def other(session: AsyncSession, principal: Principal, account_id: UUID) -> Account:
    """Return another account, locked; 404 if none, 403 if the caller's.

    A superadmin does not act on itself through these routes.
    """
    found = await session.get(Account, account_id, with_for_update=True)
    if found is None or found.erased_at is not None:
        raise HTTPException(HTTPStatus.NOT_FOUND)
    if found.id == principal.account.id:
        raise HTTPException(HTTPStatus.FORBIDDEN, "A superadmin does not act on itself here")
    return found


async def managed(
    session: AsyncSession, principal: Principal, account_id: UUID, permission: Permission
) -> Account:
    """Return another account the caller acts on, locked.

    The superadmin acts on any. The account of a tenant needs the
    permission, and acts only on one of its tenant that its role
    reaches: one of another tenant, or of another division for whoever
    is of one, is a 404, as one that does not exist.
    """
    actor = principal.account
    if permission not in await roles.of(session, actor):
        raise HTTPException(HTTPStatus.FORBIDDEN, f"The role has no {permission}")
    if actor.role == Role.SUPERADMIN:
        return await other(session, principal, account_id)
    found = await session.get(Account, account_id, with_for_update=True)
    if found is None or found.tenant_id != actor.tenant_id or found.erased_at is not None:
        raise HTTPException(HTTPStatus.NOT_FOUND)
    if actor.division_id not in {None, found.division_id}:
        raise HTTPException(HTTPStatus.NOT_FOUND)
    if not await roles.reaches(session, actor, found):
        raise HTTPException(HTTPStatus.FORBIDDEN, "The role does not reach the account")
    return found


def check_fits(target: Account, role: Role) -> None:
    """Answer 409 to a role of a division for whoever is of none.

    And to one of the whole tenant for whoever is of a division.
    """
    if not roles.fits(role, target.division_id):
        raise HTTPException(HTTPStatus.CONFLICT, "The role is not of the division of the account")


async def approve(
    session: AsyncSession, principal: Principal, target: Account, role: Role, client: Client
) -> None:
    """Approve an account that joined a tenant, giving it its role.

    The role is one the caller gives; one approved already is a 409.
    """
    if target.approved_at is not None:
        raise HTTPException(HTTPStatus.CONFLICT, "The account is approved")
    if not await roles.grants(session, principal.account, role):
        raise HTTPException(HTTPStatus.FORBIDDEN, "The caller does not give the role")
    check_fits(target, role)
    previous, target.role = target.role, role
    target.approved_at = datetime.now(UTC)
    row = changed("authz_change", EventLevel.WARN, principal, client, target)
    row.details = {"from": previous.value, "to": role.value, "approved": True}
    session.add(row)
    admin_event(session, principal, client, "user_approved", ("account", str(target.id)))
    name = await tenants.name_of(session, target.tenant_id)
    await notices.notify(session, target, notices.Notice.ACCOUNT_APPROVED, name=name)


async def create(
    session: AsyncSession,
    principal: Principal,
    account_id: UUID,
    body: AccountCreate,
    context: tuple[Client, str],
) -> tuple[Account, bool]:
    """Create an account, with no authenticator, and say if it is new.

    Its holder takes it with the code of the recovery, at the address
    the superadmin set: a superadmin too, until it signs in. Repeated,
    it finds the same account; another one with the ID is a 409.
    """
    client, language = context
    found = await session.get(Account, account_id, with_for_update=True)
    if found is not None:
        if found.id == principal.account.id:
            raise HTTPException(HTTPStatus.FORBIDDEN, "A superadmin does not act on itself here")
        if (found.email, found.phone, found.role) != (body.email, body.phone, body.role):
            raise HTTPException(HTTPStatus.CONFLICT, "Another account has the ID")
        return found, False
    if not roles.fits(body.role, None):
        raise HTTPException(HTTPStatus.CONFLICT, "The role is of a division")
    kind = Address.EMAIL if body.email is not None else Address.PHONE
    column = Account.email if kind == Address.EMAIL else Account.phone
    await account.check_free(session, None, column == body.address)
    await held_addresses.check(session, None, body.address)
    target = Account(
        id=account_id, email=body.email, phone=body.phone, role=body.role, language=language
    )
    session.add(target)
    await session.flush()
    if body.phone is not None:
        sms.bind(session, target)
    await recovery.reopen(session, target, kind, granted=True)
    row = changed("user_created", EventLevel.WARN, principal, client, target)
    row.details = events.changes("account", {"identifier": body.address, "role": body.role})
    session.add(row)
    admin_event(session, principal, client, "user_created", ("account", str(target.id)))
    await notices.notify(session, target, notices.Notice.ACCOUNT_CREATED)
    return target, True


async def set_role(
    session: AsyncSession, principal: Principal, target: Account, role: Role, client: Client
) -> None:
    """Give another account a role; it rules from its next request.

    The same role changes nothing. The account of a tenant gives only a
    role it gives (roles.gives).
    """
    if target.role == role:
        return
    if target.tenant_id is not None and role == Role.SUPERADMIN:
        raise HTTPException(HTTPStatus.CONFLICT, "The superadmin has no tenant")
    actor = principal.account
    if actor.role != Role.SUPERADMIN and not await roles.grants(session, actor, role):
        raise HTTPException(HTTPStatus.FORBIDDEN, "The caller does not give the role")
    check_fits(target, role)
    previous, target.role = target.role, role
    row = changed("authz_change", EventLevel.WARN, principal, client, target)
    row.details = {"from": previous.value, "to": role.value}
    session.add(row)
    admin_event(session, principal, client, "authz_change", ("account", str(target.id)))
    await notices.notify(session, target, notices.Notice.ROLE_CHANGED)


async def disable(
    session: AsyncSession, principal: Principal, target: Account, client: Client
) -> None:
    """Disable an account: it loses its authenticators and sessions.

    It keeps its email and its phone. One already disabled stays. The
    product stops first what the account has running.
    """
    if target.disabled_at is not None:
        return
    await cleanup.disabling(session, target)
    # Before its sessions end: their devices hear it too.
    await notices.notify(session, target, notices.Notice.ACCOUNT_DISABLED)
    target.disabled_at = datetime.now(UTC)
    for model in LOST:
        await session.execute(sa.delete(model).where(model.account_id == target.id))
    closed = AccountSession.account_id == target.id
    await sessions.close_where(session, closed, client, "account_disabled")
    session.add(changed("user_archived", EventLevel.WARN, principal, client, target))
    admin_event(session, principal, client, "user_archived", ("account", str(target.id)))


async def enable(
    session: AsyncSession, principal: Principal, target: Account, client: Client
) -> None:
    """Enable a disabled account again, without what it lost."""
    if target.disabled_at is None:
        return
    target.disabled_at = None
    closed = AccountSession.account_id == target.id
    await sessions.close_where(session, closed, client, "account_disabled")
    row = changed("user_updated", EventLevel.WARN, principal, client, target)
    row.details = events.changes("account", {"disabled_at": None})
    session.add(row)
    admin_event(session, principal, client, "user_updated", ("account", str(target.id)))


async def delete(
    session: AsyncSession, principal: Principal, target: Account, client: Client
) -> None:
    """Delete another account, with every address notified.

    Deleting one that waits for its approval is rejecting it.
    """
    admin_event(session, principal, client, "user_deleted", ("account", str(target.id)))
    notice = (notices.Notice.ACCOUNT_DELETED, "")
    if target.approved_at is None:
        name = await tenants.name_of(session, target.tenant_id)
        notice = (notices.Notice.ACCOUNT_REJECTED, name)
    await account.erase(session, target, client, principal.account, notice)


async def set_address(
    session: AsyncSession,
    principal: Principal,
    target: Account,
    address: tuple[Address, str],
    client: Client,
) -> None:
    """Give an account an email or a phone that its holder has.

    The holder goes on with the code of the recovery: a superadmin
    takes it only at the address another superadmin set.
    """
    kind, value = address
    column = Account.email if kind == Address.EMAIL else Account.phone
    # A PUT repeated finds the same account with it.
    taken = (column == value) & (Account.id != target.id)
    await account.check_free(session, target.tenant_id, taken)
    await held_addresses.check(session, target.tenant_id, value)
    if kind == Address.EMAIL:
        previous, target.email = target.email, value
        notice = notices.Notice.EMAIL_CHANGED
    else:
        previous, target.phone = target.phone, value
        await sms.rebind(session, target)
        notice = notices.Notice.PHONE_CHANGED
    await recovery.reopen(session, target, kind, granted=target.role == Role.SUPERADMIN)
    row = changed("user_updated", EventLevel.WARN, principal, client, target)
    row.details = events.changes("account", {kind.value: value})
    session.add(row)
    admin_event(session, principal, client, "user_updated", ("account", str(target.id)))
    await notices.notify(session, target, notice, previous=previous)


async def close_sessions(
    session: AsyncSession, principal: Principal, target: Account, client: Client
) -> None:
    """Close every session of another account."""
    closed = AccountSession.account_id == target.id
    await sessions.close_where(session, closed, client, "closed_by_admin")
    admin_event(session, principal, client, "session_logout", ("account", str(target.id)))


async def close_all(session: AsyncSession, principal: Principal, client: Client) -> None:
    """Close the sessions of every account but the one that calls."""
    others = AccountSession.id != principal.session.id
    await sessions.close_where(session, others, client, "closed_by_admin")
    admin_event(session, principal, client, "session_logout", ("account_session", None))


async def check_approves(session: AsyncSession, principal: Principal) -> None:
    """Require the permission of approving, which frees an address.

    In the whole tenant: a held address does not say its division.
    """
    if Permission.APPROVE not in await roles.of(session, principal.account):
        raise HTTPException(HTTPStatus.FORBIDDEN, f"The role has no {Permission.APPROVE}")
    if principal.account.division_id is not None:
        raise HTTPException(HTTPStatus.FORBIDDEN, "The account is of a division")


async def find_held(
    session: AsyncSession, principal: Principal, search: HeldSearch
) -> HeldAddress:
    """Return the held address of the tenant of the caller, or 404."""
    await check_approves(session, principal)
    tenant_id = tenant_of(principal, search.tenant_id)
    found = await session.scalar(held_addresses.matching(tenant_id, search.address))
    if found is None:
        raise HTTPException(HTTPStatus.NOT_FOUND)
    return found


async def free_held(
    session: AsyncSession, principal: Principal, address_id: UUID, client: Client
) -> None:
    """Let a held address register again, in a new account.

    One of another tenant is a 404, as one that does not exist.
    """
    await check_approves(session, principal)
    found = await session.get(HeldAddress, address_id, with_for_update=True)
    actor = principal.account
    if found is None or (actor.role != Role.SUPERADMIN and found.tenant_id != actor.tenant_id):
        raise HTTPException(HTTPStatus.NOT_FOUND)
    await session.delete(found)
    target = ("held_address", str(address_id))
    admin_event(session, principal, client, "address_freed", target)
