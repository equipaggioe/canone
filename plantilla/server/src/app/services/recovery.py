"""Recover an account: the code sent, the saved code and the wait."""

import base64
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from http import HTTPStatus
from uuid import UUID, uuid4

import sqlalchemy as sa
from fastapi import HTTPException
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.database import SessionFactory
from app.enums import Address, EventLevel, Method, Role
from app.errors import (
    INVALID_CODE,
    RECOVERY_DISABLED,
    USER_VERIFICATION_REQUIRED,
    AppError,
    KeptError,
)
from app.models.account.account import Account
from app.models.account.account_session import AccountSession
from app.models.account.passkey import Passkey
from app.models.account.password import Password
from app.models.account.recovery import Recovery
from app.models.account.recovery_address import RecoveryAddress
from app.models.account.recovery_code import RecoveryCode
from app.models.account.throttled import Throttled
from app.models.event.event_log import EventLog
from app.schemas.auth import (
    Identifier,
    PasskeyCreationOptions,
    PasskeyRecovery,
    PasswordRecovery,
    RecoveryProof,
)
from app.services import (
    attestation,
    authenticators,
    codes,
    events,
    limits,
    messages,
    notices,
    passwords,
    scope,
    sessions,
    tenants,
)
from app.services.attestation import Created
from app.services.authenticators import WAIT_FROM
from app.services.sessions import Client

PURPOSE = "recover"
# A passkey account with only the code of its email waits this long.
DELAY = timedelta(hours=24)
# 80 random bits: 16 characters of base32.
SAVED_BYTES = 10


@dataclass(frozen=True)
class Outcome:
    """Whether a recovery waits, and the new saved code if any."""

    pending: bool
    recovery_code: str | None


def address_of(identifier: Identifier) -> Address:
    """Name the address a code goes to."""
    return Address.EMAIL if identifier.email is not None else Address.PHONE


def event(
    action: str, level: EventLevel, client: Client, account: Account | None, **details: object
) -> EventLog:
    """Build an event of the recovery of an account."""
    return events.event(
        action,
        level,
        actor_id=account.id if account else None,
        target_type="recovery",
        target_id=str(account.id) if account else None,
        ip_address=client.ip_address,
        user_agent=client.user_agent,
        details=details,
    )


def column_of(identifier: Identifier) -> sa.ColumnElement[bool]:
    """Match the accounts of an email or a phone."""
    if identifier.email:
        return Account.email == identifier.email
    return Account.phone == identifier.phone


async def find(
    session: AsyncSession, identifier: Identifier, tenant_id: UUID | None = None
) -> list[Account]:
    """Find the accounts of an email or a phone, one of each tenant.

    Only that of tenant_id, if it came.
    """
    return await tenants.holders(session, column_of(identifier), tenant_id)


def refuse_closed(account: Account, row: RecoveryAddress) -> None:
    """Answer 403 to a disabled account, or to a superadmin.

    Another superadmin recovers a superadmin: only the address it set
    takes the code.
    """
    sessions.check_enabled(account)
    if account.role == Role.SUPERADMIN and row.granted_at is None:
        raise HTTPException(HTTPStatus.FORBIDDEN, "A superadmin does not recover with a code")


async def way(session: AsyncSession, account: Account, address: Address) -> RecoveryAddress:
    """Lock the failures of an address, made if missing."""
    await session.execute(
        insert(RecoveryAddress)
        .values(account_id=account.id, address=address)
        .on_conflict_do_nothing()
    )
    row = await session.get(RecoveryAddress, (account.id, address), with_for_update=True)
    assert row is not None
    return row


async def admit(row: Throttled, client: Client, account: Account) -> None:
    """Refuse a way that is disabled, or before its wait."""
    if row.disabled_at is not None:
        raise AppError(RECOVERY_DISABLED)
    early = event("authn_login_fail_max", EventLevel.WARN, client, account, maxlimit=WAIT_FROM)
    await authenticators.admit(row, datetime.now(UTC), early)


def fail(
    session: AsyncSession, row: Throttled, client: Client, account: Account, way: str
) -> KeptError:
    """Count a failure of a way, and answer 400 invalid-code."""
    disabled = authenticators.fail(row, datetime.now(UTC))
    session.add(event("authn_login_fail", EventLevel.WARN, client, account, way=way))
    if disabled:
        session.add(
            event("authn_login_lock", EventLevel.WARN, client, account, reason="failures", way=way)
        )
    return KeptError(AppError(INVALID_CODE))


async def reopen(
    session: AsyncSession, account: Account, address: Address, *, granted: bool
) -> None:
    """Start the way of a new address with no failures.

    The address another superadmin set takes the code of a superadmin.
    """
    granted_at = datetime.now(UTC) if granted else None
    await session.execute(
        insert(RecoveryAddress)
        .values(account_id=account.id, address=address, granted_at=granted_at)
        .on_conflict_do_update(
            index_elements=[RecoveryAddress.account_id, RecoveryAddress.address],
            set_={"failures": 0, "retry_at": None, "disabled_at": None, "granted_at": granted_at},
        )
    )


async def send_code(
    session: AsyncSession, identifier: Identifier, client: Client, language: str, host: str
) -> UUID:
    """Send the code to recover to an address, or answer 404."""
    await codes.check_open(client)
    found = await find(session, identifier)
    if not found:
        raise await codes.unknown(client)
    address = address_of(identifier)
    # An address of several tenants: the code proves it, and the one
    # who presents it names the account.
    if len(found) == 1:
        await scope.candidate(session, found[0])
        row = await way(session, found[0], address)
        refuse_closed(found[0], row)
        await admit(row, client, found[0])
    if address == Address.EMAIL:
        assert identifier.email is not None
        await limits.take(client, *codes.email_rules(identifier.email))
        code = await codes.issue(PURPOSE, identifier.email)
        return await codes.send_email(identifier.email, code, language)
    assert identifier.phone is not None
    await limits.take(client, *codes.sms_rules(identifier.phone, client))
    code = await codes.issue(PURPOSE, identifier.phone)
    return await codes.send_sms(
        identifier.phone, codes.sms_text(code, language, host, client.piece)
    )


async def check_saved(
    session: AsyncSession, account: Account, saved: str, client: Client
) -> RecoveryCode:
    """Return the saved code of the account if it is this one."""
    row = await session.get(RecoveryCode, account.id, with_for_update=True)
    if row is None:
        session.add(
            event(
                "authn_login_fail",
                EventLevel.WARN,
                client,
                account,
                reason="no_code",
                way="saved_code",
            )
        )
        raise KeptError(AppError(INVALID_CODE))
    await admit(row, client, account)
    if not await run_in_threadpool(passwords.hasher.verify, saved, row.hash):
        raise fail(session, row, client, account, "saved_code")
    authenticators.succeed(row)
    return row


async def check(
    session: AsyncSession, proof: RecoveryProof, saved: str | None, client: Client
) -> tuple[Account, RecoveryCode | None]:
    """Return the account of a right code, and its saved code if sent.

    Each wrong code counts against its way. The code stays: the step
    that applies the recovery spends it.
    """
    found = await find(session, proof, proof.tenant_id)
    if not found:
        session.add(event("authn_login_fail", EventLevel.WARN, client, None))
        raise KeptError(AppError(INVALID_CODE))
    account = found[0] if len(found) == 1 else await chosen(session, proof, client, found)
    await scope.candidate(session, account)
    row = await way(session, account, address_of(proof))
    refuse_closed(account, row)
    await admit(row, client, account)
    if not await codes.take(PURPOSE, proof.address, proof.code, keep=True):
        raise fail(session, row, client, account, address_of(proof).value)
    authenticators.succeed(row)
    # The code proved the account: the transaction goes on in its scope.
    await scope.of(session, account)
    found_saved = await check_saved(session, account, saved, client) if saved is not None else None
    return account, found_saved


async def open_ways(
    session: AsyncSession, address: Address, found: list[Account]
) -> list[tuple[Account, RecoveryAddress]]:
    """Return the accounts whose way of the address takes the code."""
    now = datetime.now(UTC)
    ways = []
    for account in found:
        async with scope.holding(session, account):
            row = await way(session, account, address)
        closed = account.disabled_at is not None or (
            account.role == Role.SUPERADMIN and row.granted_at is None
        )
        waits = row.disabled_at is not None or (row.retry_at is not None and now < row.retry_at)
        if not closed and not waits:
            ways.append((account, row))
    return ways


async def chosen(
    session: AsyncSession, proof: RecoveryProof, client: Client, found: list[Account]
) -> Account:
    """Settle an address of several tenants: the right code names them.

    Only the accounts whose way takes the code count. A wrong code
    counts against each; a right one, of several, answers 409 with
    their tenants, and stays.
    """
    address = address_of(proof)
    ways = await open_ways(session, address, found)
    if len(ways) == 1:
        return ways[0][0]
    if not ways:
        session.add(event("authn_login_fail", EventLevel.WARN, client, None))
        raise KeptError(AppError(INVALID_CODE))
    if not await codes.take(PURPOSE, proof.address, proof.code, keep=True):
        for account, row in ways:
            async with scope.holding(session, account):
                disabled = authenticators.fail(row, datetime.now(UTC))
            session.add(event("authn_login_fail", EventLevel.WARN, client, account, way=address))
            if disabled:
                session.add(
                    event(
                        "authn_login_lock",
                        EventLevel.WARN,
                        client,
                        account,
                        reason="failures",
                        way=address,
                    )
                )
        raise KeptError(AppError(INVALID_CODE))
    raise await tenants.required(session, [account for account, _ in ways])


def new_saved() -> str:
    """Make a saved code: 80 random bits in base32."""
    return base64.b32encode(secrets.token_bytes(SAVED_BYTES)).decode()


async def replace_saved(
    session: AsyncSession, account: Account, row: RecoveryCode | None
) -> tuple[str, bool]:
    """Make the saved code of the account; tell if it had none.

    A new code starts with no failures.
    """
    code = new_saved()
    digest = await run_in_threadpool(passwords.hash_password, code)
    if row is None:
        session.add(RecoveryCode(account_id=account.id, hash=digest))
        return code, True
    row.hash, row.created_at = digest, datetime.now(UTC)
    row.failures, row.retry_at, row.disabled_at = 0, None, None
    return code, False


async def create_saved(
    session: AsyncSession, account: Account, client: Client
) -> tuple[str, bool]:
    """Make the saved code that the holder asked for, and notify."""
    row = await session.get(RecoveryCode, account.id, with_for_update=True)
    code, new = await replace_saved(session, account, row)
    session.add(event("sensitive_create", EventLevel.INFO, client, account, kind="saved_code"))
    await notices.notify(session, account, notices.Notice.RECOVERY_CODE_CREATED)
    return code, new


async def has_passkey(session: AsyncSession, account: Account) -> bool:
    """Tell whether the account has a passkey."""
    found = sa.select(sa.exists().where(Passkey.account_id == account.id))
    return bool(await session.scalar(found))


async def apply_password(
    session: AsyncSession, account: Account, digest: str, client: Client
) -> None:
    """Set the password of the account: it starts with no failures."""
    row = await session.get(Password, account.id, with_for_update=True)
    now = datetime.now(UTC)
    if row is None:
        session.add(Password(account_id=account.id, hash=digest, created_at=now, changed_at=now))
    else:
        row.hash, row.changed_at = digest, now
        row.failures, row.retry_at, row.disabled_at = 0, None, None
    passwords.changed(session, account, client)


def pend(
    account: Account,
    address: Address,
    password: str | None,
    created: Created | None,
    name: str | None,
) -> Recovery:
    """Write the recovery that waits, with its new authenticator."""
    row = Recovery(
        account_id=account.id,
        address=address,
        applies_at=datetime.now(UTC) + DELAY,
        password_hash=password,
    )
    if created is not None:
        row.credential_id, row.public_key = created.credential_id, created.public_key
        row.sign_count, row.uv_initialized = created.sign_count, created.user_verified
        row.transports, row.passkey_name = created.transports, name
        row.backup_eligible, row.backup_state = created.backup_eligible, created.backup_state
    return row


async def settle(
    session: AsyncSession,
    account: Account,
    proof: RecoveryProof,
    saved: RecoveryCode | None,
    client: Client,
    new: tuple[str | None, Created | None, str | None],
) -> Outcome:
    """Apply the recovery now, or in 24 hours, and notify every address.

    The saved code is spent and replaced. A passkey account with only
    the code of its email waits.
    """
    await codes.drop(PURPOSE, proof.address)
    password, created, name = new
    address = address_of(proof)
    replaced = (await replace_saved(session, account, saved))[0] if saved is not None else None
    if address == Address.EMAIL and saved is None and await has_passkey(session, account):
        await session.execute(sa.delete(Recovery).where(Recovery.account_id == account.id))
        session.add(pend(account, address, password, created, name))
        session.add(event("sensitive_create", EventLevel.WARN, client, account, address=address))
        await notices.notify(session, account, notices.Notice.RECOVERY_PENDING)
        return Outcome(pending=True, recovery_code=None)
    if password is not None:
        await apply_password(session, account, password, client)
    if created is not None and name is not None:
        attestation.keep(session, account, created, name, uuid4(), client)
    await notices.notify(session, account, notices.Notice.RECOVERED)
    return Outcome(pending=False, recovery_code=replaced)


async def password(session: AsyncSession, body: PasswordRecovery, client: Client) -> Outcome:
    """Reset or add the password with the code.

    A password on the blocklist keeps the code.
    """
    account, saved = await check(session, body, body.recovery_code, client)
    authenticators.refuse(account.role, Method.PASSWORD)
    passwords.check_new(session, account, body.password, client)
    digest = await run_in_threadpool(passwords.hash_password, body.password)
    return await settle(session, account, body, saved, client, (digest, None, None))


async def options(
    session: AsyncSession, body: RecoveryProof, client: Client
) -> PasskeyCreationOptions:
    """Start the passkey of a recovery: the code opens the options.

    They carry the passkeys of the account, which only the code shows.
    """
    account, _ = await check(session, body, None, client)
    existing = list(
        await session.scalars(sa.select(Passkey).where(Passkey.account_id == account.id))
    )
    name = await tenants.label(session, account.tenant_id, body.address)
    return await attestation.options(account.user_handle, name, existing)


async def passkey(session: AsyncSession, body: PasskeyRecovery, client: Client) -> Outcome:
    """Link a passkey with the code; the passkey is checked first."""
    created = await attestation.create(session, body.credential, client)
    account, saved = await check(session, body, body.recovery_code, client)
    if created.user_handle != account.user_handle:
        raise HTTPException(HTTPStatus.BAD_REQUEST, "The options were of another account")
    authenticators.refuse(account.role, Method.PASSKEY)
    if account.role == Role.SUPERADMIN and not created.user_verified:
        raise AppError(USER_VERIFICATION_REQUIRED)
    new = (None, created, body.passkey_name)
    return await settle(session, account, body, saved, client, new)


async def pending(session: AsyncSession, account: Account) -> Recovery | None:
    """Return the recovery of the account that waits, if any."""
    return await session.get(Recovery, account.id)


async def cancel(session: AsyncSession, account: Account, client: Client, reason: str) -> bool:
    """Delete the recovery that waits; tell whether there was one."""
    deleted = await session.execute(
        sa.delete(Recovery).where(Recovery.account_id == account.id).returning(Recovery.account_id)
    )
    if deleted.first() is None:
        return False
    session.add(event("sensitive_delete", EventLevel.INFO, client, account, reason=reason))
    return True


async def signed_in(session: AsyncSession, account: Account, client: Client) -> None:
    """Forget the failures of the recovery, and cancel what waits.

    Whoever signs in holds an authenticator of the account.
    """
    await session.execute(
        sa.delete(RecoveryAddress).where(RecoveryAddress.account_id == account.id)
    )
    await session.execute(
        sa.update(RecoveryCode)
        .where(RecoveryCode.account_id == account.id)
        .values(failures=0, retry_at=None, disabled_at=None)
    )
    await cancel(session, account, client, "sign_in")


def waiting_passkey(row: Recovery, account: Account) -> tuple[str, Created]:
    """Read the passkey of a recovery: its check keeps it whole."""
    assert row.credential_id is not None
    assert row.public_key is not None
    assert row.sign_count is not None
    assert row.uv_initialized is not None
    assert row.backup_eligible is not None
    assert row.backup_state is not None
    assert row.transports is not None
    assert row.passkey_name is not None
    return row.passkey_name, Created(
        user_handle=account.user_handle,
        credential_id=row.credential_id,
        public_key=row.public_key,
        sign_count=row.sign_count,
        user_verified=row.uv_initialized,
        backup_eligible=row.backup_eligible,
        backup_state=row.backup_state,
        transports=row.transports,
    )


async def apply(session: AsyncSession, row: Recovery, client: Client) -> None:
    """Apply a recovery whose wait ended, and notify every address.

    A passkey whose credential another account took meanwhile is left
    out, with its event.
    """
    account = await session.get(Account, row.account_id)
    assert account is not None
    await session.delete(row)
    # A recovery that raced with the disabling may have left one.
    if account.disabled_at is not None:
        session.add(event("sensitive_delete", EventLevel.INFO, client, account, reason="disabled"))
        return
    if row.password_hash is not None:
        await apply_password(session, account, row.password_hash, client)
    elif row.credential_id is not None:
        taken = sa.select(sa.exists().where(Passkey.credential_id == row.credential_id))
        if await session.scalar(taken):
            session.add(
                event(
                    "input_validation_fail",
                    EventLevel.WARN,
                    client,
                    account,
                    reason="credential_taken",
                )
            )
            return
        name, created = waiting_passkey(row, account)
        attestation.keep(session, account, created, name, uuid4(), client)
    await notices.notify(session, account, notices.Notice.RECOVERED)


async def reset_passkeys(address: str, tenant_id: UUID | None = None) -> str:
    """Delete the passkeys and the sessions of an account; give a code.

    The task reset-passkeys, the last resort of whoever operates the
    server: the code, at that address, links a new passkey, also for a
    superadmin, and every address hears. An address of several tenants
    needs the tenant.
    """
    field = "email" if "@" in address else "phone"
    identifier = Identifier.model_validate({field: address})
    client = Client(ip_address=None, user_agent=None)
    async with SessionFactory.begin() as session:
        await scope.platform(session)
        found = await find(session, identifier, tenant_id)
        if not found:
            raise LookupError(f"No account has {identifier.address}")
        if len(found) > 1:
            raise LookupError(f"{identifier.address} is in several tenants: name one")
        account = found[0]
        if account.disabled_at is not None:
            raise LookupError(f"The account of {identifier.address} is disabled")
        await session.execute(sa.delete(Passkey).where(Passkey.account_id == account.id))
        closed = AccountSession.account_id == account.id
        await sessions.close_where(session, closed, client, "passkeys_reset")
        await cancel(session, account, client, "passkeys_reset")
        await reopen(session, account, address_of(identifier), granted=True)
        session.add(event("sensitive_delete", EventLevel.WARN, client, account, kind="passkeys"))
        await notices.notify(session, account, notices.Notice.PASSKEYS_RESET)
        code = await codes.issue(PURPOSE, identifier.address)
    await messages.flush(session)
    return code


async def apply_due() -> None:
    """Apply the recoveries whose 24 hours ended: the task recover."""
    client = Client(ip_address=None, user_agent=None)
    async with SessionFactory.begin() as session:
        await scope.platform(session)
        due = await session.scalars(
            sa.select(Recovery)
            .where(Recovery.applies_at <= datetime.now(UTC))
            .with_for_update(skip_locked=True)
        )
        for row in list(due):
            await apply(session, row, client)
    await messages.flush(session)
