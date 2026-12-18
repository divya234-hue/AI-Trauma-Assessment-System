"""Create the case, assessment, review, transcription and audit tables.

Databases made by the earlier create_all() setup already have `cases`; that
table and its rows are kept and only the `source` column is added.

Revision ID: 0001
Revises:
"""

from alembic import op
import sqlalchemy as sa


revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if inspector.has_table("cases"):
        columns = {column["name"] for column in inspector.get_columns("cases")}
        if "source" not in columns:
            op.add_column(
                "cases",
                sa.Column(
                    "source",
                    sa.String(16),
                    nullable=False,
                    server_default="bundled",
                ),
            )
    else:
        op.create_table(
            "cases",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("case_id", sa.String(32), nullable=False),
            sa.Column("language", sa.String(32), nullable=False),
            sa.Column("text", sa.String(), nullable=False),
            sa.Column("data_label", sa.String(16), nullable=False),
            sa.Column(
                "source", sa.String(16), nullable=False, server_default="bundled"
            ),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.CheckConstraint(
                "data_label = 'synthetic'", name="ck_cases_synthetic_only"
            ),
        )
        op.create_index("ix_cases_case_id", "cases", ["case_id"], unique=True)

    op.create_table(
        "assessments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("case_pk", sa.Integer(), sa.ForeignKey("cases.id"), nullable=False),
        sa.Column("engine_version", sa.String(32), nullable=False),
        sa.Column("result", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_assessments_case_pk", "assessments", ["case_pk"])
    op.create_index("ix_assessments_created_at", "assessments", ["created_at"])

    op.create_table(
        "reviews",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("case_pk", sa.Integer(), sa.ForeignKey("cases.id"), nullable=False, unique=True),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("conclusion", sa.String(), nullable=False),
        sa.Column("support_pathways", sa.JSON(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column("completed_at", sa.DateTime()),
        sa.CheckConstraint(
            "status IN ('pending', 'in_review', 'further_review', 'reviewed')",
            name="ck_reviews_status",
        ),
    )
    op.create_index("ix_reviews_status", "reviews", ["status"])
    op.create_index("ix_reviews_completed_at", "reviews", ["completed_at"])

    op.create_table(
        "review_notes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("review_id", sa.Integer(), sa.ForeignKey("reviews.id"), nullable=False),
        sa.Column("text", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_review_notes_review_id", "review_notes", ["review_id"])

    op.create_table(
        "indicator_corrections",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("review_id", sa.Integer(), sa.ForeignKey("reviews.id"), nullable=False),
        sa.Column("indicator", sa.String(32), nullable=False),
        sa.Column("decision", sa.String(16), nullable=False),
        sa.Column("reason", sa.String(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint(
            "review_id", "indicator", name="uq_correction_indicator"
        ),
        sa.CheckConstraint(
            "decision IN ('confirmed', 'rejected', 'added')",
            name="ck_corrections_decision",
        ),
    )

    op.create_table(
        "transcriptions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("source", sa.String(16), nullable=False),
        sa.Column("language", sa.String(16), nullable=False),
        sa.Column("model_size", sa.String(16), nullable=False),
        sa.Column("machine_text", sa.String(), nullable=False),
        sa.Column("corrected_text", sa.String()),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("corrected_at", sa.DateTime()),
    )

    op.create_table(
        "audit_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("case_pk", sa.Integer(), sa.ForeignKey("cases.id")),
        sa.Column("action", sa.String(32), nullable=False),
        sa.Column("detail", sa.String(200), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_audit_events_case_pk", "audit_events", ["case_pk"])
    op.create_index("ix_audit_events_created_at", "audit_events", ["created_at"])


def downgrade() -> None:
    raise NotImplementedError(
        "Downgrading would delete review data; restore a file backup instead."
    )
