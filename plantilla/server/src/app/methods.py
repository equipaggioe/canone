"""The ways to sign in that this product offers, and what each role may.

autenticacion.md: each repository chooses them, any of them.
"""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.enums import Method, Permission, Role
from app.models.account.account import Account
from app.schemas.base import InputSchema

METHODS: frozenset[Method] = frozenset({Method.PASSKEY, Method.PASSWORD, Method.SMS})

# autenticacion.md, «Cuentas»: the methods of an account that is not a
# superadmin, among METHODS: the ones the pieces it uses offer.
USER_METHODS: frozenset[Method] = METHODS

# autenticacion.md, «Cuentas»: whoever has an address registers, or
# else only the first superadmin, and a superadmin creates the rest.
OPEN_REGISTRATION = True

# autenticacion.md, «Roles y permisos»: the permissions each role but
# the superadmin, who has them all, starts with. A seeder writes them
# once in role_permission; from then on a superadmin changes them.
PERMISSIONS: dict[Role, frozenset[Permission]] = {Role.USER: frozenset()}

# autenticacion.md, «Divisiones»: the roles of a division of a tenant;
# the rest are of the whole tenant.
DIVISION_ROLES: frozenset[Role] = frozenset()

# autenticacion.md, «Divisiones»: the permissions that hold within a
# division. Any other reaches the whole tenant, and no role of a
# division takes it.
DIVISION_PERMISSIONS: frozenset[Permission] = frozenset(
    {Permission.APPROVE, Permission.RECOVER, Permission.VERIFY}
)

# autenticacion.md, «Tenants»: the roles that join a tenant by its link
# and sign in without an approval, as its customers, and a division, if
# it opened its link. They never manage accounts; the rest of the people
# of a tenant wait.
OPEN_ROLES: frozenset[Role] = frozenset()

# autenticacion.md, «Tenants»: the role of whoever founds a tenant by
# themself, and signs in at once; a role of the whole tenant that
# approves. None: only a superadmin creates a tenant.
FOUNDER_ROLE: Role | None = None

# autenticacion.md, «Cuentas»: whether the email and the phone of a
# deleted account register again only once whoever approves frees them.
HOLD_ADDRESSES = False

# autenticacion.md, «Invitaciones»: the path of the page that accepts an
# invitation, which reads the token in the fragment of its link.
INVITATION_PAGE = "/invitation"


class JoinData(InputSchema):
    """What one who joins a tenant writes, besides the address.

    autenticacion.md, «Tenants»: the fields the product asks for, as the
    name; POST /api/auth/join takes them in data.
    """


class OpenJoinData(InputSchema):
    """What one who joins with an open role writes, besides the address.

    POST /api/auth/join/cookie and /token take it in data.
    """


async def joined(session: AsyncSession, account: Account, data: JoinData | OpenJoinData) -> None:
    """Keep what one who joins wrote, in a table of the product.

    In the transaction that creates the account, in its tenant.
    """
    del session, account, data


class FoundData(InputSchema):
    """What whoever founds a tenant writes, besides the address.

    And besides its name. POST /api/auth/found/cookie and /token take
    it in data.
    """


async def founded(session: AsyncSession, account: Account, data: FoundData) -> None:
    """Keep what whoever founds a tenant wrote, in a product table.

    In the transaction that creates the tenant and the account, in it.
    """
    del session, account, data


class InviteData(InputSchema):
    """What whoever invites writes of the person, besides the address.

    autenticacion.md, «Invitaciones»: the invitation keeps it until the
    person accepts.
    """


async def inviting(
    session: AsyncSession,
    within: tuple[UUID | None, UUID | None],
    role: Role,
    data: InviteData,
) -> None:
    """Refuse what whoever invites wrote, if it is not taken.

    Before the invitation exists, with its tenant and its division: what
    a schema cannot tell, as a number that another person has.
    """
    del session, within, role, data


class AcceptData(InputSchema):
    """What the invited one writes to accept.

    What only that person knows, as a number whoever invites wrote.
    """


def matches(invited: InviteData, answer: AcceptData) -> bool:
    """Tell whether the answer is of the person who was invited."""
    del invited, answer
    return True


async def accepted(session: AsyncSession, account: Account, data: InviteData) -> None:
    """Keep what whoever invited wrote, in a table of the product.

    In the transaction that creates the account, in its tenant.
    """
    del session, account, data
