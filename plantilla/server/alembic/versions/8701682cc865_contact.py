"""The contact: its requests, their messages, its addresses and the notices of the superadmins.

Only a server with the contact has it (fastapi.md, «Contacto»).

Revision ID: 8701682cc865
Revises: 82f87036a005
Create Date: 2026-12-22 13:03:06.181505

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '8701682cc865'
down_revision: Union[str, Sequence[str], None] = '82f87036a005'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# The role of the server, named as the app.
ROLE = "PRODUCTO"


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('contact_address',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=True), nullable=False),
    sa.Column('address', sa.TEXT(), nullable=False),
    sa.Column('reply', sa.Boolean(), nullable=False),
    sa.Column('created_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('address = lower(address)', name=op.f('ck_contact_address_address_lowercase')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_contact_address')),
    sa.UniqueConstraint('address', name=op.f('uq_contact_address_address'))
    )
    op.create_index('ix_contact_address_reply', 'contact_address', ['reply'], unique=True, postgresql_where=sa.text('reply'))
    op.create_table('contact_request',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('name', sa.TEXT(), nullable=False),
    sa.Column('email', sa.TEXT(), nullable=False),
    sa.Column('language', sa.TEXT(), nullable=False),
    sa.Column('created_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('last_message_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('email = lower(email)', name=op.f('ck_contact_request_email_lowercase')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_contact_request'))
    )
    op.create_index('ix_contact_request_last_message_at', 'contact_request', ['last_message_at'], unique=False)
    op.create_table('contact_message',
    sa.Column('id', sa.Uuid(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('request_id', sa.Uuid(), nullable=False),
    sa.Column('incoming', sa.Boolean(), nullable=False),
    sa.Column('body', sa.TEXT(), nullable=False),
    sa.Column('message_id', sa.TEXT(), nullable=True),
    sa.Column('created_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['request_id'], ['contact_request.id'], name=op.f('fk_contact_message_request_id_contact_request'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_contact_message'))
    )
    op.create_index('ix_contact_message_request_id_created_at', 'contact_message', ['request_id', 'created_at'], unique=False)
    op.create_table('contact_notice',
    sa.Column('account_id', sa.Uuid(), nullable=False),
    sa.Column('channel', sa.Enum('email', 'sms', 'none', name='noticechannel', native_enum=False, create_constraint=True, length=None), nullable=False),
    sa.Column('notified_at', postgresql.TIMESTAMP(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['account_id'], ['account.id'], name=op.f('fk_contact_notice_account_id_account'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('account_id', name=op.f('pk_contact_notice'))
    )
    op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON contact_request, contact_message, contact_address, contact_notice TO {ROLE}")


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('contact_notice')
    op.drop_index('ix_contact_message_request_id_created_at', table_name='contact_message')
    op.drop_table('contact_message')
    op.drop_index('ix_contact_request_last_message_at', table_name='contact_request')
    op.drop_table('contact_request')
    op.drop_index('ix_contact_address_reply', table_name='contact_address', postgresql_where=sa.text('reply'))
    op.drop_table('contact_address')
