"""The accounts that a superadmin manages."""

from uuid import UUID

from app.enums import Role
from app.schemas.auth import Email, Identifier, Phone
from app.schemas.base import InputSchema, Schema, Timestamp
from app.schemas.page import PageParams


class AccountCreate(Identifier):
    """An account a superadmin creates: an address the holder has.

    The holder takes it with the code of the recovery.
    """

    role: Role


class RoleSet(InputSchema):
    """The role a superadmin gives another account."""

    role: Role


class Approval(InputSchema):
    """The role that whoever approves gives an account of a tenant."""

    role: Role


class AccountSummary(Schema):
    """An account in the list of a superadmin, or of its tenant.

    approvedAt is null while the account waits for its approval.
    """

    id: UUID
    tenant_id: UUID | None
    division_id: UUID | None
    email: str | None
    phone: str | None
    role: Role
    created_at: Timestamp
    approved_at: Timestamp | None
    disabled_at: Timestamp | None


class AccountFilter(PageParams):
    """A page of the accounts, by an exact email or phone if given.

    Those of a tenant or of a division, and only those that wait for
    their approval. The account of a tenant sees only its own, and that
    of a division, only its division.
    """

    email: Email | None = None
    phone: Phone | None = None
    tenant_id: UUID | None = None
    division_id: UUID | None = None
    pending: bool = False


class EmailSet(InputSchema):
    """The email a superadmin gives an account: one the holder has."""

    email: Email


class PhoneSet(InputSchema):
    """The phone a superadmin gives an account: one the holder has."""

    phone: Phone
