"""How a superadmin hears of new messages, and when it last did."""

from datetime import datetime
from enum import StrEnum
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class NoticeChannel(StrEnum):
    """By what the notice goes; without a row, by email."""

    EMAIL = "email"
    SMS = "sms"
    NONE = "none"


class ContactNotice(Base):
    """The channel a superadmin chose, and the last notice it got."""

    __tablename__ = "contact_notice"

    account_id: Mapped[UUID] = mapped_column(sa.ForeignKey("account.id", ondelete="CASCADE"), primary_key=True)
    channel: Mapped[NoticeChannel]
    notified_at: Mapped[datetime | None]
