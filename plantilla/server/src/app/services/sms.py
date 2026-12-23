"""Sign in with the code of an SMS: the phone is its authenticator."""

from datetime import UTC, datetime
from http import HTTPStatus
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.enums import EventLevel, Method
from app.errors import INVALID_CODE, AppError, KeptError
from app.models.account.account import Account
from app.models.account.phone import Phone
from app.models.event.event_log import EventLog
from app.services import authenticators, codes, events, limits, notices, scope, sessions, tenants
from app.services.authenticators import WAIT_FROM
from app.services.sessions import Client

PURPOSE = "sms"


def event(
    action: str,
    level: EventLevel,
    phone: str,
    client: Client,
    account: Account | None = None,
    **details: object,
) -> EventLog:
    """Build the event of a login with the code of an SMS."""
    return events.event(
        action,
        level,
        actor_id=account.id if account else None,
        actor_label=phone,
        target_type="phone",
        target_id=str(account.id) if account else None,
        ip_address=client.ip_address,
        user_agent=client.user_agent,
        details=details,
    )


async def find(
    session: AsyncSession, phone: str, tenant_id: UUID | None = None
) -> list[tuple[Account, Phone]]:
    """Find the accounts of a phone and lock their failures.

    One of each tenant that has the phone, or only that of the tenant
    that came. Every writer of a number binds it: an account without its
    row in phone is an error of the server, not an unknown phone.
    """
    found = await tenants.holders(session, Account.phone == phone, tenant_id)
    async with scope.crossing(session):
        return [
            (account, await session.get_one(Phone, account.id, with_for_update=True))
            for account in found
        ]


def admissible(found: tuple[Account, Phone], now: datetime) -> bool:
    """Tell whether an account of a phone signs in with its code now."""
    account, row = found
    waits = row.retry_at is not None and now < row.retry_at
    return (
        account.disabled_at is None
        and Method.SMS in authenticators.of(account.role)
        and row.disabled_at is None
        and not waits
    )


async def send_code(
    session: AsyncSession, phone: str, client: Client, language: str, host: str
) -> UUID:
    """Send the code to sign in, or answer 404 to an unknown phone.

    A disabled phone, one before its wait, or the phone of an account
    whose role has no code by SMS gets no SMS. A phone of several
    tenants gets it if one of its accounts may sign in with it.
    """
    await codes.check_open(client)
    found = await find(session, phone)
    if not found:
        raise await codes.unknown(client)
    now = datetime.now(UTC)
    if len(found) == 1 or not any(admissible(pair, now) for pair in found):
        account, row = found[0]
        sessions.check_enabled(account)
        authenticators.refuse(account.role, Method.SMS)
        early = event(
            "authn_login_fail_max", EventLevel.WARN, phone, client, account, maxlimit=WAIT_FROM
        )
        await authenticators.admit(row, now, early)
    await limits.take(client, *codes.sms_rules(phone, client))
    code = await codes.issue(PURPOSE, phone)
    return await codes.send_sms(phone, codes.sms_text(code, language, host, client.piece))


def failed(
    session: AsyncSession, phone: str, client: Client, found: tuple[Account, Phone], now: datetime
) -> None:
    """Count a wrong code against the phone of an account."""
    account, row = found
    disabled = authenticators.fail(row, now)
    session.add(event("authn_login_fail", EventLevel.WARN, phone, client, account))
    if disabled:
        session.add(
            event("authn_login_lock", EventLevel.WARN, phone, client, account, reason="failures")
        )


async def chosen(
    session: AsyncSession,
    login: tuple[str, str],
    client: Client,
    found: list[tuple[Account, Phone]],
) -> tuple[Account, Phone]:
    """Settle a phone of several tenants: the right code names them.

    Only the accounts that may sign in with it count. A wrong code
    counts against each; a right one, of several, answers 409 with
    their tenants and keeps the code for the request that names one.
    """
    phone, code = login
    now = datetime.now(UTC)
    open_ones = [pair for pair in found if admissible(pair, now)]
    if not open_ones:
        session.add(event("authn_login_fail", EventLevel.WARN, phone, client))
        raise KeptError(AppError(INVALID_CODE))
    if len(open_ones) == 1:
        return open_ones[0]
    if not await codes.take(PURPOSE, phone, code, keep=True):
        for pair in open_ones:
            async with scope.holding(session, pair[0]):
                failed(session, phone, client, pair, now)
        raise KeptError(AppError(INVALID_CODE))
    raise await tenants.required(session, [account for account, _ in open_ones])


async def check(
    session: AsyncSession, login: tuple[str, str], client: Client, tenant_id: UUID | None = None
) -> Account:
    """Return the account of a right code, or answer 400 invalid-code.

    A wrong code counts against the phone, and stays with its event, as
    in any account. An unknown phone gets the same answer. A phone of
    several tenants is settled by the code, or by the tenant that came.
    """
    phone, code = login
    found = await find(session, phone, tenant_id)
    if not found:
        session.add(event("authn_login_fail", EventLevel.WARN, phone, client))
        raise KeptError(AppError(INVALID_CODE))
    account, row = found[0] if len(found) == 1 else await chosen(session, login, client, found)
    await scope.candidate(session, account)
    sessions.check_enabled(account)
    now = datetime.now(UTC)
    early = event(
        "authn_login_fail_max", EventLevel.WARN, phone, client, account, maxlimit=WAIT_FROM
    )
    await authenticators.admit(row, now, early)
    if not await codes.take(PURPOSE, phone, code):
        failed(session, phone, client, (account, row), now)
        raise KeptError(AppError(INVALID_CODE))
    authenticators.refuse(account.role, Method.SMS)
    retries = authenticators.succeed(row)
    if retries:
        session.add(
            event(
                "authn_login_successafterfail",
                EventLevel.INFO,
                phone,
                client,
                account,
                retries=retries,
            )
        )
    else:
        session.add(event("authn_login_success", EventLevel.INFO, phone, client, account))
    return account


def bind(session: AsyncSession, account: Account) -> None:
    """Make the phone of a new account its authenticator."""
    session.add(Phone(account_id=account.id))


async def rebind(session: AsyncSession, account: Account) -> None:
    """Make a new phone of the account its authenticator.

    Another number is another authenticator: it waits nothing, and
    starts enabled.
    """
    row = await session.get(Phone, account.id, with_for_update=True)
    if row is None:
        bind(session, account)
        return
    row.changed_at = datetime.now(UTC)
    row.failures, row.retry_at, row.disabled_at = 0, None, None


async def enable(session: AsyncSession, account: Account, client: Client) -> None:
    """Enable the disabled phone of the account again.

    It binds the phone again: its failures go to zero, and every address
    hears. A phone that is not disabled stays as it is.
    """
    if account.phone is None:
        raise HTTPException(HTTPStatus.CONFLICT, "The account has no phone")
    row = await session.get_one(Phone, account.id, with_for_update=True)
    if row.disabled_at is None:
        return
    authenticators.enable(row)
    row.changed_at = datetime.now(UTC)
    session.add(
        events.event(
            "sensitive_update",
            EventLevel.INFO,
            actor_id=account.id,
            target_type="phone",
            target_id=str(account.id),
            ip_address=client.ip_address,
            user_agent=client.user_agent,
        )
    )
    await notices.notify(session, account, notices.Notice.PHONE_ENABLED)
