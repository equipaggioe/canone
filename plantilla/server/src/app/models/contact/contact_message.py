"""A message of a request: of the person, or an answer."""

from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, CreatedAt, UuidPk


class ContactMessage(Base):
    """The text, who wrote it and, for an email, its Message-ID.

    The id of an answer is the id of its email at Equipaggio, which
    writes it in its Message-ID: the reply of the person brings it in
    In-Reply-To.
    """

    __tablename__ = "contact_message"
    __table_args__ = (sa.Index("ix_contact_message_request_id_created_at", "request_id", "created_at"),)

    id: Mapped[UuidPk]
    request_id: Mapped[UUID] = mapped_column(sa.ForeignKey("contact_request.id", ondelete="CASCADE"))
    # True when the person wrote it; false for an answer of a
    # superadmin.
    incoming: Mapped[bool]
    body: Mapped[str]
    # The Message-ID of an email that came, to answer in its thread.
    message_id: Mapped[str | None]
    created_at: Mapped[CreatedAt]
