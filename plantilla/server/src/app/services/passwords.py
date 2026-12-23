"""Check a password, and add or change one."""

import unicodedata
from datetime import UTC, datetime
from http import HTTPStatus
from pathlib import Path

import sqlalchemy as sa
from fastapi import HTTPException
from pwdlib import PasswordHash
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.enums import EventLevel, Method
from app.errors import PASSWORD_BLOCKED, AppError, KeptError
from app.models.account.account import Account
from app.models.account.password import Password
from app.models.event.event_log import EventLog
from app.schemas.auth import PasswordLogin
from app.services import authenticators, events, notices, scope, tenants
from app.services.authenticators import WAIT_FROM
from app.services.sessions import Client, Principal

# Argon2id with 64 MiB, 3 passes and 4 lanes.
hasher = PasswordHash.recommended()


def words(name: str) -> frozenset[str]:
    """Read a list of the app, one password a line, in casefold."""
    lines = (Path(__file__).parent.parent / name).read_text(encoding="utf-8").splitlines()
    return frozenset(unicodedata.normalize("NFC", line).casefold() for line in lines if line)


# It comes from the list of the NCSC, by scripts/bloqueo.py of Canone.
BLOCKLIST = words("blocklist.txt")


def blocked(password: str) -> bool:
    """Tell whether the whole password is on the blocklist, any case."""
    return unicodedata.normalize("NFC", password).casefold() in BLOCKLIST


def hash_password(password: str) -> str:
    """Hash a password in NFC."""
    return hasher.hash(unicodedata.normalize("NFC", password))


async def find(session: AsyncSession, login: PasswordLogin) -> list[tuple[Account, Password]]:
    """Find the accounts of the login and lock their passwords.

    One of each tenant that has the address, or only that of the tenant
    that came.
    """
    identifier = Account.email == login.email if login.email else Account.phone == login.phone
    query = (
        sa.select(Account, Password)
        .join(Password, Password.account_id == Account.id)
        .where(identifier)
        .order_by(Account.created_at, Account.id)
        .with_for_update(of=Password)
    )
    if login.tenant_id is not None:
        query = query.where(Account.tenant_id == login.tenant_id)
    async with scope.crossing(session):
        return [(account, password) for account, password in await session.execute(query)]


def event(
    action: str,
    level: EventLevel,
    login: PasswordLogin,
    client: Client,
    account: Account | None = None,
    **details: object,
) -> EventLog:
    """Build the event of a login with a password."""
    return events.event(
        action,
        level,
        actor_id=account.id if account else None,
        actor_label=login.email or login.phone,
        target_type="password",
        ip_address=client.ip_address,
        user_agent=client.user_agent,
        details=details,
    )


async def matches(login: PasswordLogin, password: Password) -> bool:
    """Tell whether the login brings the password."""
    normalized = unicodedata.normalize("NFC", login.password)
    return await run_in_threadpool(hasher.verify, normalized, password.hash)


def failed(
    session: AsyncSession, login: PasswordLogin, client: Client, found: tuple[Account, Password]
) -> None:
    """Count a wrong password against an account, with its events."""
    account, password = found
    disabled = authenticators.fail(password, datetime.now(UTC))
    session.add(event("authn_login_fail", EventLevel.WARN, login, client, account))
    if disabled:
        session.add(
            event("authn_login_lock", EventLevel.WARN, login, client, account, reason="failures")
        )


async def chosen(
    session: AsyncSession,
    login: PasswordLogin,
    client: Client,
    found: list[tuple[Account, Password]],
) -> tuple[Account, Password]:
    """Return the one account whose password the login brings.

    The address is in several tenants: an account disabled or before
    its wait is left out. A password of none counts against each; one
    of several answers 409 with their tenants, and counts nothing.
    """
    now = datetime.now(UTC)
    open_ones = [
        pair
        for pair in found
        if pair[1].disabled_at is None and (pair[1].retry_at is None or pair[1].retry_at <= now)
    ]
    matched = [pair for pair in open_ones if await matches(login, pair[1])]
    if not matched:
        for pair in open_ones:
            async with scope.holding(session, pair[0]):
                failed(session, login, client, pair)
        if not open_ones:
            session.add(event("authn_login_fail", EventLevel.WARN, login, client))
        raise KeptError(HTTPException(HTTPStatus.UNAUTHORIZED))
    if len(matched) > 1:
        raise await tenants.required(session, [account for account, _ in matched])
    return matched[0]


async def check(session: AsyncSession, login: PasswordLogin, client: Client) -> Account:
    """Return the account of a right password, or answer 401.

    A wrong password, or an unknown account, raises a KeptError: the
    failure and its event stay. Where the product offers the passkey,
    a superadmin with the right password gets 403: only whoever knows
    the password sees it. An address of several tenants is settled by
    the password, or by the tenant that came.
    """
    found = await find(session, login)
    if not found:
        session.add(event("authn_login_fail", EventLevel.WARN, login, client))
        raise KeptError(HTTPException(HTTPStatus.UNAUTHORIZED))
    if len(found) > 1:
        account, password = await chosen(session, login, client, found)
        await scope.candidate(session, account)
    else:
        account, password = found[0]
        await scope.candidate(session, account)
        early = event(
            "authn_login_fail_max", EventLevel.WARN, login, client, account, maxlimit=WAIT_FROM
        )
        await authenticators.admit(password, datetime.now(UTC), early)
        if not await matches(login, password):
            failed(session, login, client, found[0])
            raise KeptError(HTTPException(HTTPStatus.UNAUTHORIZED))
    authenticators.refuse(account.role, Method.PASSWORD)
    retries = authenticators.succeed(password)
    if retries:
        session.add(
            event(
                "authn_login_successafterfail",
                EventLevel.INFO,
                login,
                client,
                account,
                retries=retries,
            )
        )
    else:
        session.add(event("authn_login_success", EventLevel.INFO, login, client, account))
    return account


def check_new(session: AsyncSession, account: Account, password: str, client: Client) -> None:
    """Refuse a password on the blocklist, and log the refusal."""
    if not blocked(password):
        return
    session.add(
        events.event(
            "authn_password_change_fail",
            EventLevel.WARN,
            actor_id=account.id,
            target_type="password",
            target_id=str(account.id),
            ip_address=client.ip_address,
            user_agent=client.user_agent,
            details={"reason": "blocklist"},
        )
    )
    raise KeptError(AppError(PASSWORD_BLOCKED))


def changed(session: AsyncSession, account: Account, client: Client) -> None:
    """Log that the password of an account was added or changed."""
    session.add(
        events.event(
            "authn_password_change",
            EventLevel.INFO,
            actor_id=account.id,
            target_type="password",
            target_id=str(account.id),
            ip_address=client.ip_address,
            user_agent=client.user_agent,
        )
    )


async def put(session: AsyncSession, principal: Principal, password: str, client: Client) -> bool:
    """Add or change the password of the account; tell if it is new.

    A change is another secret: it waits nothing. The sessions stay, and
    the app offers to close the others. Where the product offers the
    passkey, a superadmin signs in only with it.
    """
    account = principal.account
    authenticators.refuse(account.role, Method.PASSWORD)
    check_new(session, account, password, client)
    digest = await run_in_threadpool(hash_password, password)
    now = datetime.now(UTC)
    row = await session.get(Password, account.id, with_for_update=True)
    if row is None:
        session.add(Password(account_id=account.id, hash=digest, created_at=now, changed_at=now))
    else:
        row.hash, row.changed_at = digest, now
        row.failures, row.retry_at, row.disabled_at = 0, None, None
    changed(session, account, client)
    notice = notices.Notice.PASSWORD_ADDED if row is None else notices.Notice.PASSWORD_CHANGED
    await notices.notify(session, account, notice)
    return row is None
