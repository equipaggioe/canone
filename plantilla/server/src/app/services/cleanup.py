"""What the product does when an account or one of its sessions ends.

autenticacion.md, «Cuentas»: each repository completes it. It runs in
the transaction that deletes or disables the account, before its
notice: if it fails, nothing changes and nobody hears. The base deletes
by itself what has a foreign key to the account with ON DELETE CASCADE;
this is for the rest, such as what stays without the account, a file
on disk or a resource in another service.
"""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.account.account import Account


async def erasing(session: AsyncSession, account: Account) -> bool:
    """Settle what the account leaves; tell whether its row stays.

    It stays, empty, if the history of the product names it: the product
    takes here its own data of the holder.
    """
    return False


async def disabling(session: AsyncSession, account: Account) -> None:
    """Stop what the account has running, as it loses its access."""


async def closing(session: AsyncSession, closed: list[tuple[UUID, UUID]]) -> None:
    """Settle what each session leaves, before its row is deleted.

    autenticacion.md, «Sesión»: every path that closes a session
    calls it with the ID and the account of each one, in its
    transaction. Deleting the account does not: erasing covers it.
    """
