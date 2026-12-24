"""The browser that receives the pushes of a session."""

from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.models.account.account_session import of_session, tenant_of_session
from app.models.base import Base


class PushSubscription(Base):
    """The Web Push subscription of each app of a session.

    The web and each PWA of the domain share the session of the
    cookie, and each one has its own subscription.
    """

    __tablename__ = "push_subscription"
    __table_args__ = of_session("push_subscription")

    session_id: Mapped[UUID] = mapped_column(sa.ForeignKey("account_session.id", ondelete="CASCADE"), primary_key=True)
    # The piece that subscribed: web, or the folder of a PWA.
    app: Mapped[str] = mapped_column(primary_key=True)
    # postgres.md: the tenant of its session, for its policy.
    tenant_id: Mapped[UUID | None] = mapped_column(sa.ForeignKey("tenant.id", ondelete="RESTRICT"), index=True, default=tenant_of_session)
    # Whoever has it sends to the browser: it goes in no log.
    endpoint: Mapped[str] = mapped_column(unique=True)
    p256dh: Mapped[str]
    auth: Mapped[str]
    language: Mapped[str]
