"""The tenants, the accounts of each, and what a role does in its own.

autenticacion.md, «Tenants». A product without tenants has none: each
account has a tenant_id of null, and none of this applies to it.
"""

from datetime import UTC, datetime
from http import HTTPStatus
from uuid import UUID

import sqlalchemy as sa
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app import methods
from app.enums import EventLevel, Permission, Role
from app.errors import TENANT_REQUIRED, AppError
from app.models.account.account import Account
from app.models.account.account_session import AccountSession
from app.models.account.tenant import Tenant
from app.models.event.event_log import EventLog
from app.services import events, scope, sessions
from app.services.sessions import Client, Principal


def contested(tenant_id: UUID | None, column: sa.ColumnElement[bool]) -> sa.ColumnElement[bool]:
    """Match the accounts whose address one new of tenant_id can't have.

    One of the same tenant, and one without a tenant; and the address of
    one without a tenant, that of no account: signing in never chooses
    between the platform and a tenant.
    """
    if tenant_id is None:
        return column
    return column & (Account.tenant_id.is_(None) | (Account.tenant_id == tenant_id))


async def holders(
    session: AsyncSession, column: sa.ColumnElement[bool], tenant_id: UUID | None
) -> list[Account]:
    """Return the accounts of an address, of tenant_id if it came.

    Without it, those of every tenant: the search of signing in and of
    recovering, which crosses them (scope.crossing).
    """
    query = sa.select(Account).where(column)
    if tenant_id is not None:
        query = query.where(Account.tenant_id == tenant_id)
    async with scope.crossing(session):
        found = await session.scalars(query.order_by(Account.created_at, Account.id))
        return list(found)


async def required(session: AsyncSession, found: list[Account]) -> AppError:
    """Return the 409 that names the tenants of the accounts found.

    Only those: whoever sent the credential matched each one.
    """
    ids = {account.tenant_id for account in found}
    rows = await session.scalars(
        sa.select(Tenant).where(Tenant.id.in_(ids)).order_by(Tenant.name, Tenant.id)
    )
    tenants = [{"id": str(row.id), "name": row.name} for row in rows]
    return AppError(TENANT_REQUIRED, extensions={"tenants": tenants})


async def label(session: AsyncSession, tenant_id: UUID | None, address: str) -> str:
    """Name an account in its passkeys: the address, and the tenant.

    The holder of an account in two tenants tells their passkeys apart.
    """
    if tenant_id is None:
        return address
    return f"{address} · {await name_of(session, tenant_id)}"


async def name_of(session: AsyncSession, tenant_id: UUID | None) -> str:
    """Return the name of the tenant of an account; none, empty."""
    if tenant_id is None:
        return ""
    return (await session.get_one(Tenant, tenant_id)).name


def permissions(role: Role) -> frozenset[str]:
    """Return the permissions of a role that is not the superadmin."""
    return frozenset(methods.PERMISSIONS.get(role, frozenset()))


def holds(account: Account, permission: Permission) -> bool:
    """Tell whether the account has the permission in its tenant.

    The superadmin has it in every tenant.
    """
    return account.role == Role.SUPERADMIN or permission in permissions(account.role)


def grants(account: Account, role: Role) -> bool:
    """Tell whether the account gives the role to one of a tenant.

    A role gives only the roles whose permissions it has; nobody gives
    the superadmin, who has no tenant.
    """
    if role == Role.SUPERADMIN:
        return False
    return account.role == Role.SUPERADMIN or permissions(role) <= permissions(account.role)


def reaches(actor: Account, target: Account) -> bool:
    """Tell whether actor acts on target: of its tenant, in its role.

    The superadmin reaches every account but its own.
    """
    if actor.id == target.id:
        return False
    if actor.role == Role.SUPERADMIN:
        return True
    same = target.tenant_id is not None and target.tenant_id == actor.tenant_id
    return same and grants(actor, target.role)


def admin_event(principal: Principal, client: Client, what: str, tenant: Tenant) -> EventLog:
    """Build the event of a change a superadmin made to a tenant."""
    return events.event(
        "authz_admin",
        EventLevel.WARN,
        actor_id=principal.account.id,
        target_type="tenant",
        target_id=str(tenant.id),
        ip_address=client.ip_address,
        user_agent=client.user_agent,
        details={"event": what},
    )


async def listing(
    session: AsyncSession, size: int, after: tuple[datetime, UUID] | None
) -> list[Tenant]:
    """Return a page of the tenants, oldest first."""
    query = sa.select(Tenant)
    if after is not None:
        query = query.where(sa.tuple_(Tenant.created_at, Tenant.id) > sa.tuple_(*after))
    return list(await session.scalars(query.order_by(Tenant.created_at, Tenant.id).limit(size)))


async def put(
    session: AsyncSession, principal: Principal, tenant_id: UUID, name: str, client: Client
) -> tuple[Tenant, bool]:
    """Create a tenant, or rename it; tell whether it is new."""
    found = await session.get(Tenant, tenant_id, with_for_update=True)
    if found is None:
        found = Tenant(id=tenant_id, name=name)
        session.add(found)
        await session.flush()
        session.add(admin_event(principal, client, "tenant_created", found))
        return found, True
    if found.name != name:
        found.name = name
        session.add(admin_event(principal, client, "tenant_updated", found))
    return found, False


async def find(session: AsyncSession, tenant_id: UUID) -> Tenant:
    """Return a tenant, locked, or answer 404."""
    found = await session.get(Tenant, tenant_id, with_for_update=True)
    if found is None:
        raise HTTPException(HTTPStatus.NOT_FOUND)
    return found


async def disable(
    session: AsyncSession, principal: Principal, tenant: Tenant, client: Client
) -> None:
    """Disable a tenant: its accounts lose their sessions and stay out.

    One already disabled stays.
    """
    if tenant.disabled_at is not None:
        return
    tenant.disabled_at = datetime.now(UTC)
    closed = AccountSession.tenant_id == tenant.id
    await sessions.close_where(session, closed, client, "tenant_disabled")
    session.add(admin_event(principal, client, "tenant_disabled", tenant))


async def enable(
    session: AsyncSession, principal: Principal, tenant: Tenant, client: Client
) -> None:
    """Enable a disabled tenant again: its accounts sign in again."""
    if tenant.disabled_at is None:
        return
    tenant.disabled_at = None
    session.add(admin_event(principal, client, "tenant_enabled", tenant))


async def joinable(session: AsyncSession, tenant_id: UUID) -> Tenant:
    """Return the tenant a link names, or answer 404.

    A disabled tenant takes no one.
    """
    found = await session.get(Tenant, tenant_id)
    if found is None or found.disabled_at is not None:
        raise HTTPException(HTTPStatus.NOT_FOUND)
    return found
