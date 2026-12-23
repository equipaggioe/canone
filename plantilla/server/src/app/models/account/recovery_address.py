"""The failures of the recovery codes to an address of an account."""

from datetime import datetime
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.enums import Address
from app.models.account.account import of_account, tenant_of_account
from app.models.account.throttled import Throttled
from app.models.base import Base


class RecoveryAddress(Throttled, Base):
    """The email or the phone as a way to recover, by its failures."""

    __tablename__ = "recovery_address"
    __table_args__ = of_account("recovery_address")

    account_id: Mapped[UUID] = mapped_column(sa.ForeignKey("account.id", ondelete="CASCADE"), primary_key=True)
    # postgres.md: the tenant of its account, for its policy.
    tenant_id: Mapped[UUID | None] = mapped_column(sa.ForeignKey("tenant.id", ondelete="RESTRICT"), index=True, default=tenant_of_account)
    address: Mapped[Address] = mapped_column(primary_key=True)
    # When another superadmin set it: it recovers a superadmin.
    granted_at: Mapped[datetime | None]
