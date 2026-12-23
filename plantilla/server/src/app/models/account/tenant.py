"""A tenant: a business whose accounts the product keeps apart."""

from datetime import datetime

from sqlalchemy.orm import Mapped

from app.models.base import Base, CreatedAt, UpdatedAt, UuidPk


class Tenant(Base):
    """Who the business is; what else it has goes in its own tables.

    A server without tenants keeps the table empty.
    """

    __tablename__ = "tenant"

    id: Mapped[UuidPk]
    name: Mapped[str]
    created_at: Mapped[CreatedAt]
    updated_at: Mapped[UpdatedAt]
    # A disabled tenant lets none of its accounts in.
    disabled_at: Mapped[datetime | None]
