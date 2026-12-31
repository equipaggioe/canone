"""What each role may do, and which roles an account gives or reaches.

autenticacion.md, «Roles y permisos». Two roles are compared by their
permissions and never by a rank: if each lacks one of the other,
neither gives nor reaches the other.
"""

from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app import methods
from app.enums import EventLevel, Permission, Role
from app.models.account.account import Account
from app.models.account.role_permission import RolePermission
from app.services import events
from app.services.sessions import Client, Principal

NONE: frozenset[Permission] = frozenset()
# What manages the accounts of a tenant: no open role takes it.
MANAGING: frozenset[Permission] = frozenset({Permission.APPROVE, Permission.RECOVER})

type Granted = dict[Role, frozenset[Permission]]


def limited(role: Role, permissions: frozenset[Permission]) -> frozenset[Permission]:
    """Leave out the permissions that a role of its kind never has.

    The role of a division has none that reaches the whole tenant, and
    an open one, which anybody takes, none that manages accounts.
    """
    if role in methods.DIVISION_ROLES:
        permissions &= methods.DIVISION_PERMISSIONS
    if role in methods.OPEN_ROLES:
        permissions -= MANAGING
    return permissions


def assignable(role: Role) -> frozenset[Permission]:
    """Return the permissions a role may be given (limited).

    None to the superadmin, who has them all, nor to the role of who
    waits.
    """
    if role in {Role.SUPERADMIN, Role.USER}:
        return NONE
    return limited(role, frozenset(Permission))


async def load(session: AsyncSession) -> Granted:
    """Read the permissions of each role that is not the superadmin."""
    granted: dict[Role, set[Permission]] = {}
    for row in await session.scalars(sa.select(RolePermission)):
        granted.setdefault(row.role, set()).add(row.permission)
    return {role: frozenset(permissions) for role, permissions in granted.items()}


def held(granted: Granted, role: Role) -> frozenset[Permission]:
    """Return the permissions a role has.

    None that its kind never has (limited), even if a row says so.
    """
    return limited(role, granted.get(role, NONE))


def owned(granted: Granted, account: Account) -> frozenset[Permission]:
    """Return the permissions of an account: all, for the superadmin.

    The role of a division without one has none: it never falls back to
    the whole tenant.
    """
    if account.role == Role.SUPERADMIN:
        return frozenset(Permission)
    if account.role in methods.DIVISION_ROLES and account.division_id is None:
        return NONE
    return held(granted, account.role)


async def of(session: AsyncSession, account: Account) -> frozenset[Permission]:
    """Read the permissions of an account."""
    return owned(await load(session), account)


def fits(role: Role, division_id: UUID | None) -> bool:
    """Tell whether an account of that division, or of none, has it.

    The role of a division needs one, and one of the tenant none. The
    role of who waits fits both.
    """
    return role == Role.USER or (role in methods.DIVISION_ROLES) == (division_id is not None)


def gives(granted: Granted, account: Account, role: Role) -> bool:
    """Tell whether the account gives the role to one of a tenant.

    Only a role without a permission it lacks, and whoever is of a
    division, only one of a division. Nobody gives the superadmin, who
    has no tenant.
    """
    if role == Role.SUPERADMIN:
        return False
    if account.role == Role.SUPERADMIN:
        return True
    if account.division_id is not None and not fits(role, account.division_id):
        return False
    return held(granted, role) <= owned(granted, account)


async def grants(session: AsyncSession, account: Account, role: Role) -> bool:
    """Read whether the account gives the role."""
    return gives(await load(session), account, role)


async def reaches(session: AsyncSession, actor: Account, target: Account) -> bool:
    """Tell whether actor acts on target: within its own, by its role.

    Whoever is of a division reaches only its division. The superadmin
    reaches every account but its own.
    """
    if actor.id == target.id:
        return False
    if actor.role == Role.SUPERADMIN:
        return True
    if target.tenant_id is None or target.tenant_id != actor.tenant_id:
        return False
    if actor.division_id not in {None, target.division_id}:
        return False
    return await grants(session, actor, target.role)


async def given(session: AsyncSession, account: Account) -> list[Role]:
    """Return the roles the account gives, in the order of Role."""
    granted = await load(session)
    return [role for role in Role if gives(granted, account, role)]


async def change(
    session: AsyncSession,
    principal: Principal,
    pair: tuple[Role, Permission],
    client: Client,
    *,
    granted: bool,
) -> bool:
    """Give a permission to a role, or take it; tell if it changed.

    It rules from the next request of each account of the role.
    """
    role, permission = pair
    row = (RolePermission.role == role) & (RolePermission.permission == permission)
    query = (
        insert(RolePermission).values(role=role, permission=permission).on_conflict_do_nothing()
        if granted
        else sa.delete(RolePermission).where(row)
    )
    if await session.scalar(query.returning(RolePermission.role)) is None:
        return False
    session.add(
        events.event(
            "privilege_permissions_changed",
            EventLevel.WARN,
            actor_id=principal.account.id,
            target_type="role",
            target_id=role.value,
            ip_address=client.ip_address,
            user_agent=client.user_agent,
            details={"permission": permission.value, "granted": granted},
        )
    )
    return True
