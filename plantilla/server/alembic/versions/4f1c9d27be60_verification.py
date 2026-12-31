"""The verifications of who a person is, their photos and the permission to decide on them.

Only a server with the verification has it (fastapi.md, «Verificación»).

Revision ID: 4f1c9d27be60
Revises: 8701682cc865
Create Date: 2026-12-30 20:40:11.402817

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '4f1c9d27be60'
down_revision: Union[str, Sequence[str], None] = '8701682cc865'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# The role of the server, named as the app.
ROLE = "PRODUCTO"
# postgres.md, «Aislamiento por tenant»: the policy of the accounts.
TENANT = "current_setting('app.scope', true) = 'platform' OR tenant_id IS NOT DISTINCT FROM (SELECT nullif(current_setting('app.tenant_id'), 'none')::uuid)"


def upgrade() -> None:
    """Upgrade schema."""
    # The permissions of the product, with verify.
    op.drop_constraint(op.f("ck_role_permission_permission"), "role_permission", type_="check")
    op.create_check_constraint(op.f("ck_role_permission_permission"), "role_permission", "permission IN ('approve', 'recover', 'verify')")
    op.create_table(
        "verification",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("account_id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=True),
        sa.Column("country", sa.TEXT(), nullable=False),
        sa.Column("document", sa.Enum("national_id", "passport", name="identitydocument", native_enum=False, create_constraint=True, length=None), nullable=False),
        sa.Column("notice", sa.TEXT(), nullable=False),
        sa.Column("consented_at", postgresql.TIMESTAMP(timezone=True), nullable=False),
        sa.Column("status", sa.Enum("draft", "submitted", "returned", "approved", "rejected", name="verificationstatus", native_enum=False, create_constraint=True, length=None), nullable=False),
        sa.Column("created_at", postgresql.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", postgresql.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("submitted_at", postgresql.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("decided_at", postgresql.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("decided_by", sa.Uuid(), nullable=True),
        sa.Column("method", sa.Enum("photos", "in_person", "video_call", name="verificationmethod", native_enum=False, create_constraint=True, length=None), nullable=True),
        sa.Column("reason", sa.TEXT(), nullable=True),
        sa.Column("expires_at", postgresql.TIMESTAMP(timezone=True), nullable=True),
        sa.CheckConstraint("country ~ '^[A-Z]{2}$'", name=op.f("ck_verification_country")),
        sa.CheckConstraint("status = 'draft' OR submitted_at IS NOT NULL", name=op.f("ck_verification_submitted")),
        sa.CheckConstraint("status IN ('draft', 'submitted') OR (decided_at IS NOT NULL AND decided_by IS NOT NULL)", name=op.f("ck_verification_decided")),
        sa.CheckConstraint("status <> 'approved' OR method IS NOT NULL", name=op.f("ck_verification_approved")),
        sa.CheckConstraint("status NOT IN ('returned', 'rejected') OR reason IS NOT NULL", name=op.f("ck_verification_refused")),
        sa.ForeignKeyConstraint(["account_id"], ["account.id"], name=op.f("fk_verification_account_id_account"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["account_id", "tenant_id"], ["account.id", "account.tenant_id"], name="fk_verification_account_tenant", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenant.id"], name=op.f("fk_verification_tenant_id_tenant"), ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_verification")),
        sa.UniqueConstraint("id", "tenant_id", name=op.f("uq_verification_id")),
    )
    op.create_index("ix_verification_account_tenant", "verification", ["account_id", "tenant_id"])
    op.create_index("ix_verification_submitted_at", "verification", ["submitted_at", "id"])
    op.create_index(op.f("ix_verification_tenant_id"), "verification", ["tenant_id"])
    op.create_index("uq_verification_open", "verification", ["account_id"], unique=True, postgresql_where=sa.text("status IN ('draft', 'submitted', 'returned')"))
    op.create_table(
        "verification_file",
        sa.Column("verification_id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=True),
        sa.Column("photo", sa.Enum("id_front", "id_back", "passport", "face", name="identityphoto", native_enum=False, create_constraint=True, length=None), nullable=False),
        sa.Column("refused", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("created_at", postgresql.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("media_type", sa.TEXT(), nullable=False),
        sa.Column("size_b", sa.Integer(), nullable=False),
        sa.Column("name", sa.TEXT(), nullable=False),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenant.id"], name=op.f("fk_verification_file_tenant_id_tenant"), ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["verification_id"], ["verification.id"], name=op.f("fk_verification_file_verification_id_verification"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["verification_id", "tenant_id"], ["verification.id", "verification.tenant_id"], name="fk_verification_file_verification_tenant", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_verification_file")),
        sa.UniqueConstraint("verification_id", "photo", name=op.f("uq_verification_file_verification_id")),
    )
    op.create_index(op.f("ix_verification_file_tenant_id"), "verification_file", ["tenant_id"])
    op.create_index("ix_verification_file_verification_tenant", "verification_file", ["verification_id", "tenant_id"])
    for table in ("verification", "verification_file"):
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"CREATE POLICY tenant ON {table} USING ({TENANT})")
    op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON verification, verification_file TO {ROLE}")


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table("verification_file")
    op.drop_table("verification")
    op.execute("DELETE FROM role_permission WHERE permission = 'verify'")
    op.drop_constraint(op.f("ck_role_permission_permission"), "role_permission", type_="check")
    op.create_check_constraint(op.f("ck_role_permission_permission"), "role_permission", "permission IN ('approve', 'recover')")
