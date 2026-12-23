"""The tenant of each transaction, which the policies of RLS read.

postgres.md, «Aislamiento por tenant». app.tenant_id is the tenant of
the account, or NONE for one without a tenant, which sees only the rows
without one; app.scope = 'platform' crosses every tenant. Without them,
a query of a table with RLS fails: it never returns every row.
"""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession

from app.enums import Role
from app.models.account.account import Account

NONE = "none"
PLATFORM = "platform"
# Where the session keeps its scope, to put it back after a crossing.
KEY = "scope"

type Scope = tuple[str, str]


def current(session: AsyncSession) -> Scope:
    """Return the scope of the transaction; none if not set."""
    return session.info.get(KEY, ("", ""))


async def put(session: AsyncSession, scope: Scope) -> None:
    """Set the tenant and the scope, until the transaction ends."""
    tenant, crossing = scope
    session.info[KEY] = scope
    await session.execute(
        sa.select(
            sa.func.set_config("app.tenant_id", tenant, True),
            sa.func.set_config("app.scope", crossing, True),
        )
    )


async def clear(session: AsyncSession) -> None:
    """Leave the transaction without a tenant, until it knows one."""
    await put(session, ("", ""))


async def tenant(session: AsyncSession, tenant_id: UUID | None) -> None:
    """Give the transaction a tenant; none sees the rows without one."""
    await put(session, (str(tenant_id) if tenant_id is not None else NONE, ""))


async def platform(session: AsyncSession) -> None:
    """Cross every tenant: a superadmin, or a task of the machine."""
    await put(session, (NONE, PLATFORM))


async def of(session: AsyncSession, account: Account) -> None:
    """Give the transaction the scope of the account it acts for.

    The superadmin crosses every tenant.
    """
    if account.role == Role.SUPERADMIN:
        await platform(session)
    else:
        await tenant(session, account.tenant_id)


@asynccontextmanager
async def crossing(session: AsyncSession) -> AsyncGenerator[None]:
    """Cross every tenant to find an account before knowing its tenant.

    Only by what whoever signs in presents: their exact address, the ID
    of their passkey, or the digest of a token or a code of the server.
    The scope before comes back after the search.
    """
    previous = current(session)
    await platform(session)
    yield
    await put(session, previous)


@asynccontextmanager
async def untenanted(session: AsyncSession) -> AsyncGenerator[None]:
    """See only the rows without a tenant, then the scope before."""
    previous = current(session)
    await tenant(session, None)
    yield
    await put(session, previous)
