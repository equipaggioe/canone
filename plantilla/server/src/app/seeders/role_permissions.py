"""The permissions each role starts with."""

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession

from app import methods
from app.models.account.role_permission import RolePermission


async def seed_role_permissions(session: AsyncSession) -> None:
    """Write the ones of methods.PERMISSIONS, only while there is none.

    From then on they are the superadmin's: a deployment neither gives
    back one that was taken nor takes one that was given.
    """
    if await session.scalar(sa.select(sa.exists().select_from(RolePermission))):
        return
    session.add_all(
        RolePermission(role=role, permission=permission)
        for role, permissions in methods.PERMISSIONS.items()
        for permission in sorted(permissions)
    )
    await session.flush()
