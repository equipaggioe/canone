"""The ways to sign in that this product offers, and what each role may.

autenticacion.md: each repository chooses them, any of them.
"""

from enum import StrEnum

from sqlalchemy.ext.asyncio import AsyncSession

from app.enums import Method, Role
from app.models.account.account import Account
from app.schemas.base import InputSchema

METHODS: frozenset[Method] = frozenset({Method.PASSKEY, Method.PASSWORD, Method.SMS})

# autenticacion.md, «Cuentas»: the methods of an account that is not a
# superadmin, among METHODS: the ones the pieces it uses offer.
USER_METHODS: frozenset[Method] = METHODS

# autenticacion.md, «Cuentas»: whoever has an address registers, or
# else only the first superadmin, and a superadmin creates the rest.
OPEN_REGISTRATION = True

# autenticacion.md, «Cuentas» and «Tenants»: the permissions of each
# role but the superadmin, who has them all, among Permission and the
# product's own. A role grants, and reaches, only the roles whose
# permissions it has.
PERMISSIONS: dict[Role, frozenset[StrEnum]] = {Role.USER: frozenset()}

# autenticacion.md, «Tenants»: the roles that join a tenant by its link
# and sign in without an approval, as its customers. They have no
# permission; the rest of the people of a tenant wait.
OPEN_ROLES: frozenset[Role] = frozenset()

# autenticacion.md, «Cuentas»: whether the email and the phone of a
# deleted account register again only once whoever approves frees them.
HOLD_ADDRESSES = False


class JoinData(InputSchema):
    """What one who joins a tenant writes, besides the address.

    autenticacion.md, «Tenants»: the fields the product asks for, as the
    name; POST /api/auth/join takes them in data.
    """


async def joined(session: AsyncSession, account: Account, data: JoinData) -> None:
    """Keep what one who joins wrote, in a table of the product.

    In the transaction that creates the account, in its tenant.
    """
    del session, account, data
