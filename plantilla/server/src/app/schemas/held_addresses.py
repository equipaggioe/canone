"""The addresses of deleted accounts, for whoever frees them."""

from uuid import UUID

from app.schemas.auth import Identifier
from app.schemas.base import Schema, Timestamp


class HeldSearch(Identifier):
    """The email or the phone to look for, exact.

    The superadmin names the tenant; the account of a tenant looks only
    in its own.
    """

    tenant_id: UUID | None = None


class HeldView(Schema):
    """When the account of the address was deleted."""

    id: UUID
    deleted_at: Timestamp
