"""The video calls of the people with an operator.

Only a server with the video calls has it (fastapi.md, «Videollamada»).

Revision ID: c5e20a7d31b4
Revises: 4f1c9d27be60
Create Date: 2026-12-31 18:05:32.118204

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'c5e20a7d31b4'
down_revision: Union[str, Sequence[str], None] = '4f1c9d27be60'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# The role of the server, named as the app.
ROLE = "PRODUCTO"
# postgres.md, «Aislamiento por tenant»: the policy of the accounts.
TENANT = "current_setting('app.scope', true) = 'platform' OR tenant_id IS NOT DISTINCT FROM (SELECT nullif(current_setting('app.tenant_id'), 'none')::uuid)"


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "video_call",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("account_id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=True),
        sa.Column("reason", sa.Enum("verification", name="callreason", native_enum=False, create_constraint=True, length=None), nullable=False),
        sa.Column("subject_id", sa.Uuid(), nullable=True),
        sa.Column("status", sa.Enum("open", "waiting", "active", "ended", name="videocallstatus", native_enum=False, create_constraint=True, length=None), nullable=False),
        sa.Column("status_at", postgresql.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("created_at", postgresql.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("attended_by", sa.Uuid(), nullable=True),
        sa.Column("attended_at", postgresql.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("started_at", postgresql.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("ended_at", postgresql.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("asked", sa.TEXT(), nullable=True),
        sa.Column("answered_at", postgresql.TIMESTAMP(timezone=True), nullable=True),
        sa.CheckConstraint("(status = 'ended') = (ended_at IS NOT NULL)", name=op.f("ck_video_call_ended")),
        sa.CheckConstraint("(attended_by IS NULL) = (attended_at IS NULL)", name=op.f("ck_video_call_attended")),
        sa.CheckConstraint("answered_at IS NULL OR asked IS NOT NULL", name=op.f("ck_video_call_answered")),
        sa.ForeignKeyConstraint(["account_id"], ["account.id"], name=op.f("fk_video_call_account_id_account"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["account_id", "tenant_id"], ["account.id", "account.tenant_id"], name="fk_video_call_account_tenant", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenant.id"], name=op.f("fk_video_call_tenant_id_tenant"), ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_video_call")),
    )
    op.create_index("ix_video_call_account_tenant", "video_call", ["account_id", "tenant_id"])
    op.create_index("ix_video_call_subject_id", "video_call", ["subject_id"], postgresql_where=sa.text("subject_id IS NOT NULL"))
    op.create_index(op.f("ix_video_call_tenant_id"), "video_call", ["tenant_id"])
    op.create_index("uq_video_call_open", "video_call", ["account_id"], unique=True, postgresql_where=sa.text("ended_at IS NULL"))
    op.execute("ALTER TABLE video_call ENABLE ROW LEVEL SECURITY")
    op.execute(f"CREATE POLICY tenant ON video_call USING ({TENANT})")
    op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON video_call TO {ROLE}")


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table("video_call")
