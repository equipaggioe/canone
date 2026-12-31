"""The divisions of a tenant: who joins one, and disabling it.

autenticacion.md, «Divisiones». The product creates them, with its own
row beside, and calls disable, enable and open_link from its routes.
"""

from datetime import UTC, datetime
from http import HTTPStatus
from uuid import UUID

import sqlalchemy as sa
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.enums import EventLevel
from app.models.account.account import Account
from app.models.account.account_session import AccountSession
from app.models.account.division import Division
from app.services import events, scope, sessions
from app.services.sessions import Client, Principal


async def joinable(session: AsyncSession, tenant_id: UUID, division_id: UUID) -> Division:
    """Return the division a link names, or answer 404.

    By its exact ID and its tenant's: one of another tenant is missing,
    and a disabled one takes no one.
    """
    query = sa.select(Division).where(Division.id == division_id, Division.tenant_id == tenant_id)
    async with scope.crossing(session):
        found = await session.scalar(query)
    if found is None or found.disabled_at is not None:
        raise HTTPException(HTTPStatus.NOT_FOUND)
    return found


def log(
    session: AsyncSession, principal: Principal, client: Client, what: str, division: Division
) -> None:
    """Log what an account did to a division."""
    session.add(
        events.event(
            "authz_admin",
            EventLevel.WARN,
            actor_id=principal.account.id,
            target_type="division",
            target_id=str(division.id),
            ip_address=client.ip_address,
            user_agent=client.user_agent,
            details={"event": what},
        )
    )


async def disable(
    session: AsyncSession, principal: Principal, division: Division, client: Client
) -> None:
    """Disable a division: its accounts lose sessions and stay out.

    One already disabled stays.
    """
    if division.disabled_at is not None:
        return
    division.disabled_at = datetime.now(UTC)
    accounts = sa.select(Account.id).where(Account.division_id == division.id)
    closed = AccountSession.account_id.in_(accounts)
    await sessions.close_where(session, closed, client, "division_disabled")
    log(session, principal, client, "division_disabled", division)


async def enable(
    session: AsyncSession, principal: Principal, division: Division, client: Client
) -> None:
    """Enable a disabled division again: its accounts sign in again."""
    if division.disabled_at is None:
        return
    division.disabled_at = None
    log(session, principal, client, "division_enabled", division)


def open_link(
    session: AsyncSession,
    principal: Principal,
    division: Division,
    client: Client,
    *,
    opened: bool,
) -> None:
    """Let the open roles join the division by its link, or stop it.

    Closed, whoever joins waits for the approval; who is in stays.
    """
    if division.open_join == opened:
        return
    division.open_join = opened
    log(session, principal, client, "link_opened" if opened else "link_closed", division)
