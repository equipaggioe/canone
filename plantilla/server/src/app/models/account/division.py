"""A division of a tenant: a part of it with people of its own."""

from datetime import datetime
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, CreatedAt, UpdatedAt, UuidPk


class Division(Base):
    """Who the division is; what else it has goes in its own tables.

    A server whose tenants have no divisions keeps the table empty.
    """

    __tablename__ = "division"
    # What an account points to, with its tenant.
    __table_args__ = (sa.UniqueConstraint("id", "tenant_id"),)

    id: Mapped[UuidPk]
    tenant_id: Mapped[UUID] = mapped_column(sa.ForeignKey("tenant.id", ondelete="RESTRICT"), index=True)
    name: Mapped[str]
    created_at: Mapped[CreatedAt]
    updated_at: Mapped[UpdatedAt]
    # Whether an open role joins it by its link without an approval.
    open_join: Mapped[bool] = mapped_column(server_default=sa.false())
    # A disabled division lets none of its accounts in.
    disabled_at: Mapped[datetime | None]
