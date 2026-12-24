"""The addresses of deleted accounts, held until someone frees them.

autenticacion.md, «Cuentas»: a product that sets HOLD_ADDRESSES does not
let whoever deleted its account register again by itself.
"""

import hashlib
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app import methods
from app.errors import ADDRESS_HELD, AppError
from app.models.account.account import Account
from app.models.account.held_address import HeldAddress
from app.services import scope


def digest(address: str) -> bytes:
    """Hash an email or a phone, as the table keeps it."""
    return hashlib.sha256(address.encode()).digest()


def matching(tenant_id: UUID | None, address: str) -> sa.Select[HeldAddress]:
    """Search an address of a tenant, or of the accounts without one."""
    return sa.select(HeldAddress).where(
        HeldAddress.digest == digest(address),
        HeldAddress.tenant_id.is_not_distinct_from(tenant_id),
    )


async def hold(session: AsyncSession, account: Account) -> None:
    """Hold the email and the phone of an account that is deleted.

    Not those of one rejected: it never was an account of the tenant.
    """
    if not methods.HOLD_ADDRESSES or account.approved_at is None:
        return
    for address in (account.email, account.phone):
        if address is not None:
            row = {"tenant_id": account.tenant_id, "digest": digest(address)}
            statement = insert(HeldAddress).values(row).on_conflict_do_nothing()
            await session.execute(statement)


async def held(session: AsyncSession, tenant_id: UUID | None, address: str) -> bool:
    """Tell whether an address is held, before knowing the tenant.

    It crosses the tenants to look, as the search of an account.
    """
    if not methods.HOLD_ADDRESSES:
        return False
    async with scope.crossing(session):
        return await session.scalar(matching(tenant_id, address)) is not None


async def check(session: AsyncSession, tenant_id: UUID | None, address: str) -> None:
    """Answer 409 if the address is held."""
    if await held(session, tenant_id, address):
        raise AppError(ADDRESS_HELD)
