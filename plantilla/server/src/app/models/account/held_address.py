"""The address of a deleted account, which its tenant holds."""

from datetime import datetime
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, UuidPk


class HeldAddress(Base):
    """An email or a phone that registers no account until it is freed.

    Only its SHA-256: whoever frees it writes the address.
    """

    __tablename__ = "held_address"
    __table_args__ = (sa.UniqueConstraint("digest", "tenant_id", postgresql_nulls_not_distinct=True),)

    id: Mapped[UuidPk]
    tenant_id: Mapped[UUID | None] = mapped_column(sa.ForeignKey("tenant.id", ondelete="RESTRICT"), index=True)
    digest: Mapped[bytes]
    deleted_at: Mapped[datetime] = mapped_column(server_default=sa.text("now()"))
