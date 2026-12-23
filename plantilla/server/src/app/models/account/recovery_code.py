"""The saved recovery code of an account."""

from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.models.account.account import of_account, tenant_of_account
from app.models.account.throttled import Throttled
from app.models.base import Base, CreatedAt


class RecoveryCode(Throttled, Base):
    """The Argon2id hash of the saved code; at most one per account."""

    __tablename__ = "recovery_code"
    __table_args__ = of_account("recovery_code")

    account_id: Mapped[UUID] = mapped_column(sa.ForeignKey("account.id", ondelete="CASCADE"), primary_key=True)
    # postgres.md: the tenant of its account, for its policy.
    tenant_id: Mapped[UUID | None] = mapped_column(sa.ForeignKey("tenant.id", ondelete="RESTRICT"), index=True, default=tenant_of_account)
    hash: Mapped[str]
    created_at: Mapped[CreatedAt]
