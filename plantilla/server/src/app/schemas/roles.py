"""The roles of the product, and what each one may do."""

from app.enums import Permission, Role
from app.schemas.base import Schema


class RoleView(Schema):
    """A role the caller gives, with its permissions.

    division tells the role of a division from one of the whole tenant.
    assignable are the permissions a superadmin may give it.
    """

    role: Role
    division: bool
    permissions: list[Permission]
    assignable: list[Permission]
