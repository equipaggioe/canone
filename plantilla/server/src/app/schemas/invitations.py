"""The invitations: what whoever invites writes, and what waits."""

from uuid import UUID

from app.enums import Role
from app.methods import InviteData
from app.schemas.auth import Identifier
from app.schemas.base import Schema, Timestamp
from app.schemas.page import PageParams


class Invite(Identifier):
    """Who is invited, by the address they have, and with which role.

    Without a tenant, that of whoever invites; and without a division,
    its own if it is of one.
    """

    tenant_id: UUID | None = None
    division_id: UUID | None = None
    role: Role
    data: InviteData


class InvitationSummary(Schema):
    """An invitation that nobody accepted yet.

    blocked is true once too many answers did not match.
    """

    id: UUID
    tenant_id: UUID | None
    division_id: UUID | None
    email: str | None
    phone: str | None
    role: Role
    data: InviteData
    created_at: Timestamp
    expires_at: Timestamp
    blocked: bool


class InvitationFilter(PageParams):
    """A page of the invitations, of a tenant or a division if given."""

    tenant_id: UUID | None = None
    division_id: UUID | None = None
