"""The tenants, their divisions, the accounts, their invitations, their permissions, their authenticators, their recovery and their sessions.

Revision ID: 82f87036a005
Revises: d34c1b992b0b
Create Date: 2026-11-22 23:35:53.199601

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '82f87036a005'
down_revision: Union[str, Sequence[str], None] = 'd34c1b992b0b'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# The role of the server, named as the app.
ROLE = "PRODUCTO"
# postgres.md, «Aislamiento por tenant»: the rows of the tenant of the
# transaction, those without a tenant to one without (app.tenant_id
# 'none'), and every row with the scope of the platform. Without a
# tenant the cast fails: a query never returns every row.
TENANT = "current_setting('app.scope', true) = 'platform' OR tenant_id IS NOT DISTINCT FROM (SELECT nullif(current_setting('app.tenant_id'), 'none')::uuid)"


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "tenant",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("name", sa.TEXT(), nullable=False),
        sa.Column("created_at", postgresql.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", postgresql.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("disabled_at", postgresql.TIMESTAMP(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_tenant")),
    )
    op.create_table(
        "division",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.TEXT(), nullable=False),
        sa.Column("created_at", postgresql.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", postgresql.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("open_join", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("disabled_at", postgresql.TIMESTAMP(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenant.id"], name=op.f("fk_division_tenant_id_tenant"), ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_division")),
        sa.UniqueConstraint("id", "tenant_id", name=op.f("uq_division_id")),
    )
    op.create_index(op.f("ix_division_tenant_id"), "division", ["tenant_id"])
    op.create_table(
        "role_permission",
        sa.Column("role", sa.TEXT(), nullable=False),
        sa.Column("permission", sa.TEXT(), nullable=False),
        sa.CheckConstraint("role IN ('superadmin', 'user')", name=op.f("ck_role_permission_role")),
        sa.CheckConstraint("permission IN ('approve', 'recover')", name=op.f("ck_role_permission_permission")),
        sa.PrimaryKeyConstraint("role", "permission", name=op.f("pk_role_permission")),
    )
    op.create_table(
        "account",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=True),
        sa.Column("division_id", sa.Uuid(), nullable=True),
        sa.Column("email", sa.TEXT(), nullable=True),
        sa.Column("phone", sa.TEXT(), nullable=True),
        sa.Column("user_handle", sa.LargeBinary(), nullable=False),
        sa.Column("role", sa.TEXT(), nullable=False),
        sa.Column("language", sa.TEXT(), nullable=False),
        sa.Column("created_at", postgresql.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("approved_at", postgresql.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("disabled_at", postgresql.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("erased_at", postgresql.TIMESTAMP(timezone=True), nullable=True),
        sa.CheckConstraint("email IS NOT NULL OR phone IS NOT NULL OR erased_at IS NOT NULL", name=op.f("ck_account_identified")),
        sa.CheckConstraint("role IN ('superadmin', 'user')", name=op.f("ck_account_role")),
        sa.CheckConstraint("division_id IS NULL OR tenant_id IS NOT NULL", name=op.f("ck_account_division")),
        sa.ForeignKeyConstraint(["division_id", "tenant_id"], ["division.id", "division.tenant_id"], name="fk_account_division_tenant", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenant.id"], name=op.f("fk_account_tenant_id_tenant"), ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_account")),
        sa.UniqueConstraint("id", "tenant_id", name=op.f("uq_account_id")),
    )
    op.create_index(op.f("ix_account_tenant_id"), "account", ["tenant_id"])
    op.create_index("ix_account_division_tenant", "account", ["division_id", "tenant_id"])
    # A tenant_id of null is one more value: the accounts without a
    # tenant share no address.
    op.create_index("uq_account_email", "account", ["email", "tenant_id"], unique=True, postgresql_nulls_not_distinct=True, postgresql_where=sa.text("email IS NOT NULL"))
    op.create_index("uq_account_phone", "account", ["phone", "tenant_id"], unique=True, postgresql_nulls_not_distinct=True, postgresql_where=sa.text("phone IS NOT NULL"))
    op.create_table(
        "invitation",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=True),
        sa.Column("division_id", sa.Uuid(), nullable=True),
        sa.Column("email", sa.TEXT(), nullable=True),
        sa.Column("phone", sa.TEXT(), nullable=True),
        sa.Column("role", sa.TEXT(), nullable=False),
        sa.Column("data", postgresql.JSONB(), nullable=False),
        sa.Column("digest", sa.LargeBinary(), nullable=False),
        sa.Column("failures", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("created_at", postgresql.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("expires_at", postgresql.TIMESTAMP(timezone=True), nullable=False),
        sa.CheckConstraint("(email IS NULL) <> (phone IS NULL)", name=op.f("ck_invitation_addressed")),
        sa.CheckConstraint("role IN ('superadmin', 'user')", name=op.f("ck_invitation_role")),
        sa.CheckConstraint("division_id IS NULL OR tenant_id IS NOT NULL", name=op.f("ck_invitation_division")),
        sa.ForeignKeyConstraint(["division_id", "tenant_id"], ["division.id", "division.tenant_id"], name="fk_invitation_division_tenant", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenant.id"], name=op.f("fk_invitation_tenant_id_tenant"), ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_invitation")),
        sa.UniqueConstraint("digest", name=op.f("uq_invitation_digest")),
    )
    op.create_index(op.f("ix_invitation_tenant_id"), "invitation", ["tenant_id"])
    op.create_index("ix_invitation_division_tenant", "invitation", ["division_id", "tenant_id"])
    # An address waits for one invitation of each tenant.
    op.create_index("uq_invitation_email", "invitation", ["email", "tenant_id"], unique=True, postgresql_nulls_not_distinct=True, postgresql_where=sa.text("email IS NOT NULL"))
    op.create_index("uq_invitation_phone", "invitation", ["phone", "tenant_id"], unique=True, postgresql_nulls_not_distinct=True, postgresql_where=sa.text("phone IS NOT NULL"))
    op.create_table(
        "held_address",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=True),
        sa.Column("digest", sa.LargeBinary(), nullable=False),
        sa.Column("deleted_at", postgresql.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenant.id"], name=op.f("fk_held_address_tenant_id_tenant"), ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_held_address")),
        sa.UniqueConstraint("digest", "tenant_id", name=op.f("uq_held_address_digest"), postgresql_nulls_not_distinct=True),
    )
    op.create_index(op.f("ix_held_address_tenant_id"), "held_address", ["tenant_id"])
    op.create_table(
        "account_session",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("account_id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=True),
        sa.Column("kind", sa.TEXT(), nullable=False),
        sa.Column("token_digest", sa.LargeBinary(), nullable=False),
        sa.Column("token_expires_at", postgresql.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("secret_digest", sa.LargeBinary(), nullable=True),
        sa.Column("previous_digest", sa.LargeBinary(), nullable=True),
        sa.Column("user_agent", sa.TEXT(), nullable=True),
        sa.Column("created_at", postgresql.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("authenticated_at", postgresql.TIMESTAMP(timezone=True), nullable=False),
        sa.Column("last_used_at", postgresql.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("kind IN ('web', 'app')", name=op.f("ck_account_session_sessionkind")),
        sa.CheckConstraint(
            "(kind = 'web' AND token_expires_at IS NULL AND secret_digest IS NULL AND previous_digest IS NULL)"
            " OR (kind = 'app' AND token_expires_at IS NOT NULL AND secret_digest IS NOT NULL)",
            name=op.f("ck_account_session_presentation"),
        ),
        sa.ForeignKeyConstraint(["account_id"], ["account.id"], name=op.f("fk_account_session_account_id_account"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenant.id"], name=op.f("fk_account_session_tenant_id_tenant"), ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_account_session")),
        sa.UniqueConstraint("id", "tenant_id", name=op.f("uq_account_session_id")),
        sa.UniqueConstraint("token_digest", name=op.f("uq_account_session_token_digest")),
    )
    op.create_index(op.f("ix_account_session_account_id"), "account_session", ["account_id"])
    op.create_index(op.f("ix_account_session_last_used_at"), "account_session", ["last_used_at"])
    op.create_index(op.f("ix_account_session_tenant_id"), "account_session", ["tenant_id"])
    op.create_table(
        "password",
        sa.Column("account_id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=True),
        sa.Column("hash", sa.TEXT(), nullable=False),
        sa.Column("failures", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("retry_at", postgresql.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("disabled_at", postgresql.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("created_at", postgresql.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("changed_at", postgresql.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["account_id"], ["account.id"], name=op.f("fk_password_account_id_account"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["account_id", "tenant_id"], ["account.id", "account.tenant_id"], name="fk_password_account_tenant", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenant.id"], name=op.f("fk_password_tenant_id_tenant"), ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("account_id", name=op.f("pk_password")),
    )
    op.create_index("ix_password_account_tenant", "password", ["account_id", "tenant_id"])
    op.create_index(op.f("ix_password_tenant_id"), "password", ["tenant_id"])
    op.create_table(
        "phone",
        sa.Column("account_id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=True),
        sa.Column("created_at", postgresql.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("changed_at", postgresql.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("failures", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("retry_at", postgresql.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("disabled_at", postgresql.TIMESTAMP(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["account_id"], ["account.id"], name=op.f("fk_phone_account_id_account"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["account_id", "tenant_id"], ["account.id", "account.tenant_id"], name="fk_phone_account_tenant", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenant.id"], name=op.f("fk_phone_tenant_id_tenant"), ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("account_id", name=op.f("pk_phone")),
    )
    op.create_index("ix_phone_account_tenant", "phone", ["account_id", "tenant_id"])
    op.create_index(op.f("ix_phone_tenant_id"), "phone", ["tenant_id"])
    op.create_table(
        "passkey",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("account_id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=True),
        sa.Column("credential_id", sa.LargeBinary(), nullable=False),
        sa.Column("public_key", sa.LargeBinary(), nullable=False),
        sa.Column("sign_count", sa.BigInteger(), nullable=False),
        sa.Column("uv_initialized", sa.Boolean(), nullable=False),
        sa.Column("transports", postgresql.ARRAY(sa.TEXT()), nullable=False),
        sa.Column("backup_eligible", sa.Boolean(), nullable=False),
        sa.Column("backup_state", sa.Boolean(), nullable=False),
        sa.Column("name", sa.TEXT(), nullable=False),
        sa.Column("created_at", postgresql.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("changed_at", postgresql.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("last_used_at", postgresql.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("failures", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("retry_at", postgresql.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("disabled_at", postgresql.TIMESTAMP(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["account_id"], ["account.id"], name=op.f("fk_passkey_account_id_account"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["account_id", "tenant_id"], ["account.id", "account.tenant_id"], name="fk_passkey_account_tenant", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenant.id"], name=op.f("fk_passkey_tenant_id_tenant"), ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_passkey")),
        sa.UniqueConstraint("credential_id", name=op.f("uq_passkey_credential_id")),
    )
    op.create_index("ix_passkey_account_tenant", "passkey", ["account_id", "tenant_id"])
    op.create_index(op.f("ix_passkey_tenant_id"), "passkey", ["tenant_id"])
    op.create_table(
        "recovery",
        sa.Column("account_id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=True),
        sa.Column("address", sa.TEXT(), nullable=False),
        sa.Column("applies_at", postgresql.TIMESTAMP(timezone=True), nullable=False),
        sa.Column("password_hash", sa.TEXT(), nullable=True),
        sa.Column("credential_id", sa.LargeBinary(), nullable=True),
        sa.Column("public_key", sa.LargeBinary(), nullable=True),
        sa.Column("sign_count", sa.BigInteger(), nullable=True),
        sa.Column("uv_initialized", sa.Boolean(), nullable=True),
        sa.Column("transports", postgresql.ARRAY(sa.TEXT()), nullable=True),
        sa.Column("backup_eligible", sa.Boolean(), nullable=True),
        sa.Column("backup_state", sa.Boolean(), nullable=True),
        sa.Column("passkey_name", sa.TEXT(), nullable=True),
        sa.Column("created_at", postgresql.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("address IN ('email', 'phone')", name=op.f("ck_recovery_address")),
        sa.CheckConstraint(
            "(password_hash IS NOT NULL AND credential_id IS NULL AND public_key IS NULL AND sign_count IS NULL"
            " AND uv_initialized IS NULL AND transports IS NULL AND backup_eligible IS NULL AND backup_state IS NULL"
            " AND passkey_name IS NULL) OR (password_hash IS NULL AND credential_id IS NOT NULL AND public_key IS NOT NULL"
            " AND sign_count IS NOT NULL AND uv_initialized IS NOT NULL AND transports IS NOT NULL"
            " AND backup_eligible IS NOT NULL AND backup_state IS NOT NULL AND passkey_name IS NOT NULL)",
            name=op.f("ck_recovery_authenticator"),
        ),
        sa.ForeignKeyConstraint(["account_id"], ["account.id"], name=op.f("fk_recovery_account_id_account"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["account_id", "tenant_id"], ["account.id", "account.tenant_id"], name="fk_recovery_account_tenant", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenant.id"], name=op.f("fk_recovery_tenant_id_tenant"), ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("account_id", name=op.f("pk_recovery")),
    )
    op.create_index("ix_recovery_account_tenant", "recovery", ["account_id", "tenant_id"])
    op.create_index(op.f("ix_recovery_tenant_id"), "recovery", ["tenant_id"])
    op.create_index(op.f("ix_recovery_applies_at"), "recovery", ["applies_at"])
    op.create_table(
        "recovery_address",
        sa.Column("account_id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=True),
        sa.Column("address", sa.TEXT(), nullable=False),
        sa.Column("granted_at", postgresql.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("failures", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("retry_at", postgresql.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("disabled_at", postgresql.TIMESTAMP(timezone=True), nullable=True),
        sa.CheckConstraint("address IN ('email', 'phone')", name=op.f("ck_recovery_address_address")),
        sa.ForeignKeyConstraint(["account_id"], ["account.id"], name=op.f("fk_recovery_address_account_id_account"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["account_id", "tenant_id"], ["account.id", "account.tenant_id"], name="fk_recovery_address_account_tenant", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenant.id"], name=op.f("fk_recovery_address_tenant_id_tenant"), ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("account_id", "address", name=op.f("pk_recovery_address")),
    )
    op.create_index("ix_recovery_address_account_tenant", "recovery_address", ["account_id", "tenant_id"])
    op.create_index(op.f("ix_recovery_address_tenant_id"), "recovery_address", ["tenant_id"])
    op.create_table(
        "recovery_code",
        sa.Column("account_id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=True),
        sa.Column("hash", sa.TEXT(), nullable=False),
        sa.Column("created_at", postgresql.TIMESTAMP(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("failures", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("retry_at", postgresql.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("disabled_at", postgresql.TIMESTAMP(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["account_id"], ["account.id"], name=op.f("fk_recovery_code_account_id_account"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["account_id", "tenant_id"], ["account.id", "account.tenant_id"], name="fk_recovery_code_account_tenant", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenant.id"], name=op.f("fk_recovery_code_tenant_id_tenant"), ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("account_id", name=op.f("pk_recovery_code")),
    )
    op.create_index("ix_recovery_code_account_tenant", "recovery_code", ["account_id", "tenant_id"])
    op.create_index(op.f("ix_recovery_code_tenant_id"), "recovery_code", ["tenant_id"])
    op.create_table(
        "push_fid",
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=True),
        sa.Column("fid", sa.TEXT(), nullable=False),
        sa.Column("language", sa.TEXT(), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["account_session.id"], name=op.f("fk_push_fid_session_id_account_session"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["session_id", "tenant_id"], ["account_session.id", "account_session.tenant_id"], name="fk_push_fid_session_tenant", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenant.id"], name=op.f("fk_push_fid_tenant_id_tenant"), ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("session_id", name=op.f("pk_push_fid")),
        sa.UniqueConstraint("fid", name=op.f("uq_push_fid_fid")),
    )
    op.create_index("ix_push_fid_session_tenant", "push_fid", ["session_id", "tenant_id"])
    op.create_index(op.f("ix_push_fid_tenant_id"), "push_fid", ["tenant_id"])
    op.create_table(
        "push_subscription",
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("app", sa.TEXT(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=True),
        sa.Column("endpoint", sa.TEXT(), nullable=False),
        sa.Column("p256dh", sa.TEXT(), nullable=False),
        sa.Column("auth", sa.TEXT(), nullable=False),
        sa.Column("language", sa.TEXT(), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["account_session.id"], name=op.f("fk_push_subscription_session_id_account_session"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["session_id", "tenant_id"], ["account_session.id", "account_session.tenant_id"], name="fk_push_subscription_session_tenant", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenant.id"], name=op.f("fk_push_subscription_tenant_id_tenant"), ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("session_id", "app", name=op.f("pk_push_subscription")),
        sa.UniqueConstraint("endpoint", name=op.f("uq_push_subscription_endpoint")),
    )
    op.create_index("ix_push_subscription_session_tenant", "push_subscription", ["session_id", "tenant_id"])
    op.create_index(op.f("ix_push_subscription_tenant_id"), "push_subscription", ["tenant_id"])
    for table in ("account", "account_session", "division", "held_address", "invitation", "passkey", "password", "phone", "push_fid", "push_subscription", "recovery", "recovery_address", "recovery_code"):
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"CREATE POLICY tenant ON {table} USING ({TENANT})")
    op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON tenant, division, account, account_session, held_address, invitation, passkey, password, phone, push_fid, push_subscription, recovery, recovery_address, recovery_code TO {ROLE}")
    op.execute(f"GRANT SELECT, INSERT, DELETE ON role_permission TO {ROLE}")


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table("push_subscription")
    op.drop_table("push_fid")
    op.drop_table("recovery_code")
    op.drop_table("recovery_address")
    op.drop_index(op.f("ix_recovery_applies_at"), table_name="recovery")
    op.drop_table("recovery")
    op.drop_table("passkey")
    op.drop_table("phone")
    op.drop_table("password")
    op.drop_index(op.f("ix_account_session_tenant_id"), table_name="account_session")
    op.drop_index(op.f("ix_account_session_last_used_at"), table_name="account_session")
    op.drop_index(op.f("ix_account_session_account_id"), table_name="account_session")
    op.drop_table("account_session")
    op.drop_table("held_address")
    op.drop_table("invitation")
    op.drop_index("uq_account_phone", table_name="account")
    op.drop_index("uq_account_email", table_name="account")
    op.drop_index("ix_account_division_tenant", table_name="account")
    op.drop_index(op.f("ix_account_tenant_id"), table_name="account")
    op.drop_table("account")
    op.drop_table("role_permission")
    op.drop_table("division")
    op.drop_table("tenant")
