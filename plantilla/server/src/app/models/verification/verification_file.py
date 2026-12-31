"""A photo of a verification: a side of a document, or the face."""

from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.enums import IdentityPhoto
from app.models.base import Base, CreatedAt
from app.models.stored import Stored


class VerificationFile(Stored, Base):
    """The photo of each kind: another one takes its place."""

    __tablename__ = "verification_file"
    __table_args__ = (
        # The photo is of the tenant of its verification.
        sa.ForeignKeyConstraint(
            ["verification_id", "tenant_id"],
            ["verification.id", "verification.tenant_id"],
            ondelete="CASCADE",
            name="fk_verification_file_verification_tenant",
        ),
        sa.Index("ix_verification_file_verification_tenant", "verification_id", "tenant_id"),
        sa.UniqueConstraint("verification_id", "photo"),
    )

    verification_id: Mapped[UUID] = mapped_column(sa.ForeignKey("verification.id", ondelete="CASCADE"))
    # postgres.md: the tenant of its verification, for its policy.
    tenant_id: Mapped[UUID | None] = mapped_column(sa.ForeignKey("tenant.id", ondelete="RESTRICT"), index=True)
    photo: Mapped[IdentityPhoto]
    # Whoever decides asked for it again; the one that replaces it is
    # born without it.
    refused: Mapped[bool] = mapped_column(server_default=sa.text("false"))
    created_at: Mapped[CreatedAt]
