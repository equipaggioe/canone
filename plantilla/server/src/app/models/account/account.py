"""An account, identified by its email or its phone."""

import secrets
from datetime import datetime
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.engine.default import DefaultExecutionContext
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
        sa.CheckConstraint("email IS NOT NULL OR phone IS NOT NULL OR erased_at IS NOT NULL", name="identified"),
        # Without a tenant its key would check nothing.
        sa.CheckConstraint("division_id IS NULL OR tenant_id IS NOT NULL", name="division"),
        # The division is of the tenant of the account.
        sa.ForeignKeyConstraint(
            ["division_id", "tenant_id"],
            ["division.id", "division.tenant_id"],
            ondelete="RESTRICT",
            name="fk_account_division_tenant",
        ),
        sa.Index("ix_account_division_tenant", "division_id", "tenant_id"),
        # What a row of the account points to, with its tenant.
        sa.UniqueConstraint("id", "tenant_id"),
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
    # Null for whoever is of the whole tenant.
    division_id: Mapped[UUID | None]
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
    # A deleted one that the history of the product names keeps its row,
    # without its email, its phone nor anything else.
    erased_at: Mapped[datetime | None]


def tenant_of_account(context: DefaultExecutionContext) -> UUID | None:
    """Return the tenant of the account of a row being inserted.

    An account the transaction does not see fails the insert.
    """
    account_id = context.get_current_parameters()["account_id"]
    query = sa.select(Account.tenant_id).where(Account.id == account_id)
    return context.connection.execute(query).scalar_one()


def of_account(table: str) -> tuple[sa.ForeignKeyConstraint, sa.Index]:
    """Keep the tenant of a row of an account that of the account.

    postgres.md, «Aislamiento por tenant»: the row carries tenant_id for
    its policy, and the key does not let it differ.
    """
    key = sa.ForeignKeyConstraint(
        ["account_id", "tenant_id"],
        ["account.id", "account.tenant_id"],
        ondelete="CASCADE",
        name=f"fk_{table}_account_tenant",
    )
    return key, sa.Index(f"ix_{table}_account_tenant", "account_id", "tenant_id")
