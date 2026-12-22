"""An address of Equipaggio where the product receives email."""

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, BigIntPk, CreatedAt


class ContactAddress(Base):
    """The address, and whether the answers go out with it."""

    __tablename__ = "contact_address"
    __table_args__ = (
        sa.CheckConstraint("address = lower(address)", name="address_lowercase"),
        # fastapi.md, «Contacto»: one address takes the replies of the
        # people.
        sa.Index("ix_contact_address_reply", "reply", unique=True, postgresql_where=sa.text("reply")),
    )

    id: Mapped[BigIntPk]
    address: Mapped[str] = mapped_column(unique=True)
    reply: Mapped[bool]
    created_at: Mapped[CreatedAt]
