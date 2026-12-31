"""A verification of who the person of an account is."""

from datetime import datetime
from enum import StrEnum
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.enums import IdentityDocument
from app.models.account.account import of_account, tenant_of_account
from app.models.base import Base, CreatedAt, UpdatedAt, UuidPk


class VerificationStatus(StrEnum):
    """Where a verification is (fastapi.md, «Verificación»)."""

    DRAFT = "draft"
    SUBMITTED = "submitted"
    RETURNED = "returned"
    APPROVED = "approved"
    REJECTED = "rejected"


class VerificationMethod(StrEnum):
    """How whoever decided checked the person."""

    PHOTOS = "photos"
    IN_PERSON = "in_person"
    VIDEO_CALL = "video_call"


class Verification(Base):
    """What the person sent, and what was decided on it.

    An account has at most one open, and the approved one holds while
    another waits.
    """

    __tablename__ = "verification"
    __table_args__ = (
        *of_account("verification"),
        # What a photo points to, with its tenant.
        sa.UniqueConstraint("id", "tenant_id"),
        sa.CheckConstraint("country ~ '^[A-Z]{2}$'", name="country"),
        sa.CheckConstraint("status = 'draft' OR submitted_at IS NOT NULL", name="submitted"),
        sa.CheckConstraint("status IN ('draft', 'submitted') OR (decided_at IS NOT NULL AND decided_by IS NOT NULL)", name="decided"),
        sa.CheckConstraint("status <> 'approved' OR method IS NOT NULL", name="approved"),
        sa.CheckConstraint("status NOT IN ('returned', 'rejected') OR reason IS NOT NULL", name="refused"),
        sa.Index("uq_verification_open", "account_id", unique=True, postgresql_where=sa.text("status IN ('draft', 'submitted', 'returned')")),
        # Whoever decides pages them, the one that waits longest first.
        sa.Index("ix_verification_submitted_at", "submitted_at", "id"),
    )

    id: Mapped[UuidPk]
    account_id: Mapped[UUID] = mapped_column(sa.ForeignKey("account.id", ondelete="CASCADE"))
    # postgres.md: the tenant of its account, for its policy.
    tenant_id: Mapped[UUID | None] = mapped_column(sa.ForeignKey("tenant.id", ondelete="RESTRICT"), index=True, default=tenant_of_account)
    # The one that issued the document, in ISO 3166-1.
    country: Mapped[str]
    document: Mapped[IdentityDocument]
    # The version of the privacy notice the person accepted, and when.
    notice: Mapped[str]
    consented_at: Mapped[datetime]
    status: Mapped[VerificationStatus]
    created_at: Mapped[CreatedAt]
    updated_at: Mapped[UpdatedAt]
    submitted_at: Mapped[datetime | None]
    decided_at: Mapped[datetime | None]
    # No foreign key: the decision outlives the account that took it.
    decided_by: Mapped[UUID | None]
    method: Mapped[VerificationMethod | None]
    # Why it was rejected, or what a photo to repeat lacks.
    reason: Mapped[str | None]
    # Null for one that is not approved, or that does not expire.
    expires_at: Mapped[datetime | None]
