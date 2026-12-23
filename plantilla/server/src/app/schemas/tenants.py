"""The tenants that a superadmin manages."""

from typing import Annotated
from uuid import UUID

from pydantic import StringConstraints

from app.schemas.base import InputSchema, Schema, Timestamp

# The name of a business, as the superadmin writes it.
TenantName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


class TenantPut(InputSchema):
    """The name of a tenant a superadmin creates or renames."""

    name: TenantName


class TenantView(Schema):
    """A tenant in the list of a superadmin."""

    id: UUID
    name: str
    created_at: Timestamp
    disabled_at: Timestamp | None
