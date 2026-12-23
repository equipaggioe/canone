"""A session of the web or of an app, one row per device."""

from datetime import datetime
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.engine.default import DefaultExecutionContext
from sqlalchemy.orm import Mapped, mapped_column

from app.enums import SessionKind
from app.models.base import Base, CreatedAt, UuidPk

# The web presents its cookie; an app, an access token that expires
# and the secret of its refresh token, current and previous.
PRESENTATION = "(kind = 'web' AND token_expires_at IS NULL AND secret_digest IS NULL AND previous_digest IS NULL) OR (kind = 'app' AND token_expires_at IS NOT NULL AND secret_digest IS NOT NULL)"


class AccountSession(Base):
    """What the web and the apps present; the SHA-256 of each token."""

    __tablename__ = "account_session"
    __table_args__ = (
        sa.CheckConstraint(PRESENTATION, name="presentation"),
        # What a row of the session points to, with its tenant.
        sa.UniqueConstraint("id", "tenant_id"),
    )

    id: Mapped[UuidPk]
    account_id: Mapped[UUID] = mapped_column(sa.ForeignKey("account.id", ondelete="CASCADE"), index=True)
    # The tenant of its account, which the row of a tenant needs for its
    # policy; null as the one of the account.
    tenant_id: Mapped[UUID | None] = mapped_column(sa.ForeignKey("tenant.id", ondelete="RESTRICT"), index=True)
    kind: Mapped[SessionKind]
    # The token of the web, or the access token of an app.
    token_digest: Mapped[bytes] = mapped_column(unique=True)
    token_expires_at: Mapped[datetime | None]
    secret_digest: Mapped[bytes | None]
    previous_digest: Mapped[bytes | None]
    # The User-Agent that opened it: the holder tells it by this.
    user_agent: Mapped[str | None]
    created_at: Mapped[CreatedAt]
    # When the holder last proved who they are: signing in or again.
    authenticated_at: Mapped[datetime]
    last_used_at: Mapped[datetime] = mapped_column(server_default=sa.text("now()"), index=True)


def tenant_of_session(context: DefaultExecutionContext) -> UUID | None:
    """Return the tenant of the session of a row being inserted.

    A session the transaction does not see fails the insert.
    """
    session_id = context.get_current_parameters()["session_id"]
    query = sa.select(AccountSession.tenant_id).where(AccountSession.id == session_id)
    return context.connection.execute(query).scalar_one()


def of_session(table: str) -> tuple[sa.ForeignKeyConstraint, sa.Index]:
    """Keep the tenant of a row of a session that of the session."""
    key = sa.ForeignKeyConstraint(
        ["session_id", "tenant_id"],
        ["account_session.id", "account_session.tenant_id"],
        ondelete="CASCADE",
        name=f"fk_{table}_session_tenant",
    )
    return key, sa.Index(f"ix_{table}_session_tenant", "session_id", "tenant_id")
