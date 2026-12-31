"""An invitation: whoever accepts it gets the account it describes."""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.enums import Role
from app.models.base import Base, CreatedAt, UuidPk

# autenticacion.md, «Invitaciones»: the fifth answer that does not match
# blocks it, until it is sent again.
FAILURES = 5


class Invitation(Base):
    """Who is invited, to what, and the digest of the link they got.

    There is no account until the invited one accepts, and accepting
    deletes the row.
    """

    __tablename__ = "invitation"
    __table_args__ = (
        sa.CheckConstraint("(email IS NULL) <> (phone IS NULL)", name="addressed"),
        # Without a tenant its key would check nothing.
        sa.CheckConstraint("division_id IS NULL OR tenant_id IS NOT NULL", name="division"),
        # The division is of the tenant of the invitation.
        sa.ForeignKeyConstraint(
            ["division_id", "tenant_id"],
            ["division.id", "division.tenant_id"],
            ondelete="RESTRICT",
            name="fk_invitation_division_tenant",
        ),
        sa.Index("ix_invitation_division_tenant", "division_id", "tenant_id"),
        # An address waits for one invitation of each tenant.
        sa.Index(
            "uq_invitation_email",
            "email",
            "tenant_id",
            unique=True,
            postgresql_nulls_not_distinct=True,
            postgresql_where=sa.text("email IS NOT NULL"),
        ),
        sa.Index(
            "uq_invitation_phone",
            "phone",
            "tenant_id",
            unique=True,
            postgresql_nulls_not_distinct=True,
            postgresql_where=sa.text("phone IS NOT NULL"),
        ),
    )

    id: Mapped[UuidPk]
    # Null for an account without a tenant, as a superadmin.
    tenant_id: Mapped[UUID | None] = mapped_column(sa.ForeignKey("tenant.id", ondelete="RESTRICT"), index=True)
    # Null for whoever will be of the whole tenant.
    division_id: Mapped[UUID | None]
    email: Mapped[str | None]
    phone: Mapped[str | None]
    role: Mapped[Role]
    # What whoever invites wrote: InviteData of methods.py.
    data: Mapped[dict[str, Any]] = mapped_column(JSONB)
    # The SHA-256 of the token of the last link sent.
    digest: Mapped[bytes] = mapped_column(unique=True)
    failures: Mapped[int] = mapped_column(server_default=sa.text("0"))
    created_at: Mapped[CreatedAt]
    expires_at: Mapped[datetime]

    @property
    def blocked(self) -> bool:
        """Tell whether too many answers did not match."""
        return self.failures >= FAILURES

    @property
    def live(self) -> bool:
        """Tell whether its link still takes an answer."""
        return not self.blocked and datetime.now(UTC) < self.expires_at
