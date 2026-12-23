"""An account, identified by its email or its phone."""

import secrets
from datetime import datetime
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.enums import Role
from app.models.base import Base, CreatedAt, UuidPk


class Account(Base):
    """Whoever signs in; the email and the phone belong to one.

    To one of each tenant: a tenant_id of null is one more value, so
    the accounts without a tenant share neither.
    """

    __tablename__ = "account"
    __table_args__ = (
        sa.CheckConstraint("email IS NOT NULL OR phone IS NOT NULL", name="identified"),
        sa.Index(
            "uq_account_email",
            "email",
            "tenant_id",
            unique=True,
            postgresql_nulls_not_distinct=True,
            postgresql_where=sa.text("email IS NOT NULL"),
        ),
        sa.Index(
            "uq_account_phone",
            "phone",
            "tenant_id",
            unique=True,
            postgresql_nulls_not_distinct=True,
            postgresql_where=sa.text("phone IS NOT NULL"),
        ),
    )

    id: Mapped[UuidPk]
    # Null for a superadmin, another account of the platform, and every
    # account of a product without tenants.
    tenant_id: Mapped[UUID | None] = mapped_column(sa.ForeignKey("tenant.id", ondelete="RESTRICT"), index=True)
    # Kept in lowercase, as the server receives it.
    email: Mapped[str | None]
    # A + and digits only.
    phone: Mapped[str | None]
    # The user handle of its passkeys: 64 random bytes.
    user_handle: Mapped[bytes] = mapped_column(default=lambda: secrets.token_bytes(64))
    role: Mapped[Role]
    # The language of its notices: the last one it signed in with.
    language: Mapped[str]
    created_at: Mapped[CreatedAt]
    # Null while the account that joined its tenant by the link waits
    # for its approval: it does not sign in. Any other is born approved.
    approved_at: Mapped[datetime | None] = mapped_column(default=sa.func.now())
    # A disabled account keeps its email and phone, and nothing else.
    disabled_at: Mapped[datetime | None]
