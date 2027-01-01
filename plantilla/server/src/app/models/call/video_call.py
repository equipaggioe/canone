"""A video call of a person with an operator."""

from datetime import datetime
from enum import StrEnum
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.enums import CallReason
from app.models.account.account import of_account, tenant_of_account
from app.models.base import Base, CreatedAt, UuidPk


class VideoCallStatus(StrEnum):
    """Who is in the room, as Equipaggio tells it.

    fastapi.md, «Videollamada».
    """

    OPEN = "open"
    WAITING = "waiting"
    ACTIVE = "active"
    ENDED = "ended"


class VideoCall(Base):
    """Who called, why, and who attended: neither video nor sound.

    An account has at most one that did not end.
    """

    __tablename__ = "video_call"
    __table_args__ = (
        *of_account("video_call"),
        sa.CheckConstraint("(status = 'ended') = (ended_at IS NOT NULL)", name="ended"),
        sa.CheckConstraint("(attended_by IS NULL) = (attended_at IS NULL)", name="attended"),
        sa.CheckConstraint("answered_at IS NULL OR asked IS NOT NULL", name="answered"),
        sa.Index("uq_video_call_open", "account_id", unique=True, postgresql_where=sa.text("ended_at IS NULL")),
        # What a reason looks for, as the calls of a verification.
        sa.Index("ix_video_call_subject_id", "subject_id", postgresql_where=sa.text("subject_id IS NOT NULL")),
    )

    # The id of its room in Equipaggio too.
    id: Mapped[UuidPk]
    account_id: Mapped[UUID] = mapped_column(sa.ForeignKey("account.id", ondelete="CASCADE"))
    # postgres.md: the tenant of its account, for its policy.
    tenant_id: Mapped[UUID | None] = mapped_column(sa.ForeignKey("tenant.id", ondelete="RESTRICT"), index=True, default=tenant_of_account)
    reason: Mapped[CallReason]
    # What the call is about, a row of the table of its reason.
    subject_id: Mapped[UUID | None]
    status: Mapped[VideoCallStatus]
    # When Equipaggio saw the status; null until it tells one.
    status_at: Mapped[datetime | None]
    created_at: Mapped[CreatedAt]
    # No foreign key: the call outlives the account that attended it.
    attended_by: Mapped[UUID | None]
    attended_at: Mapped[datetime | None]
    # When both were in the room for the first time.
    started_at: Mapped[datetime | None]
    ended_at: Mapped[datetime | None]
    # The photo the operator asked for last, and when it came.
    asked: Mapped[str | None]
    answered_at: Mapped[datetime | None]
