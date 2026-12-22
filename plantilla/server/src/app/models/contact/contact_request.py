"""A request of someone who wrote, by the form or by email."""

from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, CreatedAt, UuidPk


class ContactRequest(Base):
    """Who wrote, its language and the time of its last message."""

    __tablename__ = "contact_request"
    __table_args__ = (
        sa.Index("ix_contact_request_last_message_at", "last_message_at"),
        sa.CheckConstraint("email = lower(email)", name="email_lowercase"),
    )

    id: Mapped[UuidPk]
    name: Mapped[str]
    email: Mapped[str]
    # The language of the form, or the base for one that came by email.
    language: Mapped[str]
    created_at: Mapped[CreatedAt]
    # fastapi.md, «Contacto»: the request goes 365 days after it.
    last_message_at: Mapped[datetime] = mapped_column(server_default=sa.text("now()"))
