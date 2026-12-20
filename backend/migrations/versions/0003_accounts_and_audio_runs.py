"""Add accounts, login sessions, named authors and audio processing records.

Existing rows keep NULL authors: they were made before there was a login.

Revision ID: 0003
Revises: 0002
"""

from alembic import op
import sqlalchemy as sa


revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("username", sa.String(32), nullable=False),
        sa.Column("display_name", sa.String(80), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("role", sa.String(16), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint(
            "role IN ('administrator', 'operator', 'reviewer')", name="ck_users_role"
        ),
    )
    op.create_index("ix_users_username", "users", ["username"], unique=True)

    op.create_table(
        "user_sessions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
    )
    op.create_index(
        "ix_user_sessions_token_hash", "user_sessions", ["token_hash"], unique=True
    )
    op.create_index("ix_user_sessions_user_id", "user_sessions", ["user_id"])

    # Plain SQL because SQLite cannot add a separate constraint afterwards.
    for table, column in (
        ("cases", "created_by_id"),
        ("reviews", "reviewer_id"),
        ("review_notes", "author_id"),
        ("indicator_corrections", "author_id"),
        ("transcriptions", "created_by_id"),
        ("audit_events", "actor_id"),
    ):
        op.execute(
            f"ALTER TABLE {table} ADD COLUMN {column} INTEGER REFERENCES users(id)"
        )

    op.create_table(
        "audio_runs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id")),
        sa.Column("source", sa.String(16), nullable=False),
        sa.Column("status", sa.String(24), nullable=False),
        sa.Column("language", sa.String(16)),
        sa.Column("model_size", sa.String(24), nullable=False),
        sa.Column("duration_seconds", sa.Float()),
        sa.Column("processing_seconds", sa.Float()),
        sa.Column("quality", sa.String(16)),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint(
            "status IN ('completed', 'no_speech_detected', 'rejected', 'failed')",
            name="ck_audio_runs_status",
        ),
    )
    op.create_index("ix_audio_runs_created_at", "audio_runs", ["created_at"])


def downgrade() -> None:
    raise NotImplementedError(
        "Restore the 'before-migration' backup with "
        "scripts/manage_database.py instead of downgrading."
    )
