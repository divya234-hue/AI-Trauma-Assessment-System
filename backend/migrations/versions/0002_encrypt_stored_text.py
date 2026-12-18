"""Encrypt stored text and record a check value for the key.

Column types do not change. init_db() makes a verified backup first and runs
this in one transaction, so a failure leaves the original values in place.

Revision ID: 0002
Revises: 0001
"""

from alembic import op
import sqlalchemy as sa

from backend.app.database.encrypted_columns import encrypt_columns, write_key_check
from backend.app.security.encryption import get_keyring


revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    keyring = get_keyring()
    op.create_table(
        "encryption_state",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("key_check", sa.String(), nullable=False),
    )
    encrypt_columns(op.get_bind(), keyring)
    write_key_check(op.get_bind(), keyring)


def downgrade() -> None:
    raise NotImplementedError(
        "Restore the 'before-migration' backup with "
        "scripts/manage_database.py instead of downgrading."
    )
