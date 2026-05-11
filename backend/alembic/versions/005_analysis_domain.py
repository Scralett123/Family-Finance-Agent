# alembic/versions/005_analysis_domain.py
"""analysis domain: monthly_reports, insights, advice, advice_feedback, chat_threads, chat_messages"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB, UUID

revision = "005"
down_revision = "004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # --- monthly_reports ---
    op.create_table(
        "monthly_reports",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "family_id",
            UUID(as_uuid=True),
            sa.ForeignKey("families.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("scope", sa.String(20), nullable=False),
        sa.Column(
            "owner_user_id",
            UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column("period_type", sa.String(20), nullable=False),
        sa.Column("period_year", sa.Integer, nullable=False),
        sa.Column("period_month", sa.Integer, nullable=True),
        sa.Column(
            "total_income",
            sa.Numeric(15, 2),
            nullable=False,
            server_default="0.00",
        ),
        sa.Column(
            "total_expense",
            sa.Numeric(15, 2),
            nullable=False,
            server_default="0.00",
        ),
        sa.Column(
            "net_savings",
            sa.Numeric(15, 2),
            nullable=False,
            server_default="0.00",
        ),
        sa.Column("saving_rate", sa.Float, nullable=True),
        sa.Column("markdown_content", sa.Text, nullable=False),
        sa.Column("chart_specs", JSONB, nullable=False, server_default="[]"),
        sa.Column(
            "generation_metadata", JSONB, nullable=False, server_default="{}"
        ),
        sa.Column(
            "status",
            sa.String(20),
            nullable=False,
            server_default="generated",
        ),
        sa.Column("notified_in_app_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("notified_email_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("first_read_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "scope IN ('personal', 'family')", name="ck_report_scope"
        ),
        sa.CheckConstraint(
            "period_type IN ('weekly', 'monthly', 'quarterly', 'yearly')",
            name="ck_report_period_type",
        ),
        sa.CheckConstraint(
            "status IN ('generating', 'generated', 'published', 'failed')",
            name="ck_report_status",
        ),
    )
    op.create_index(
        "ix_monthly_reports_family_id", "monthly_reports", ["family_id"]
    )
    op.create_index(
        "ix_monthly_reports_owner_user_id", "monthly_reports", ["owner_user_id"]
    )
    op.create_index(
        "ix_monthly_reports_deleted_at", "monthly_reports", ["deleted_at"]
    )
    op.create_index(
        "ix_report_unique_per_period",
        "monthly_reports",
        [
            "family_id",
            "scope",
            "owner_user_id",
            "period_type",
            "period_year",
            "period_month",
        ],
        unique=True,
        postgresql_where=sa.text("deleted_at IS NULL"),
    )
    op.create_index(
        "ix_report_family_time",
        "monthly_reports",
        ["family_id", "period_year", "period_month"],
        postgresql_where=sa.text("deleted_at IS NULL"),
    )

    # --- insights ---
    op.create_table(
        "insights",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "report_id",
            UUID(as_uuid=True),
            sa.ForeignKey("monthly_reports.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "family_id",
            UUID(as_uuid=True),
            sa.ForeignKey("families.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("insight_type", sa.String(30), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("content", sa.Text, nullable=False),
        sa.Column(
            "severity", sa.String(20), nullable=False, server_default="info"
        ),
        sa.Column(
            "significance_score", sa.Float, nullable=False, server_default="0.0"
        ),
        sa.Column("related_data", JSONB, nullable=False, server_default="{}"),
        sa.Column(
            "display_order", sa.Integer, nullable=False, server_default="0"
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.CheckConstraint(
            "insight_type IN ('category_anomaly', 'merchant_anomaly', "
            "'trend_change', 'goal_progress', 'saving_pattern')",
            name="ck_insight_type",
        ),
        sa.CheckConstraint(
            "severity IN ('info', 'warning', 'alert')", name="ck_insight_severity"
        ),
    )
    op.create_index("ix_insights_report_id", "insights", ["report_id"])
    op.create_index("ix_insights_family_id", "insights", ["family_id"])
    op.create_index(
        "ix_insight_report_order", "insights", ["report_id", "display_order"]
    )

    # --- advice ---
    op.create_table(
        "advice",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "report_id",
            UUID(as_uuid=True),
            sa.ForeignKey("monthly_reports.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "family_id",
            UUID(as_uuid=True),
            sa.ForeignKey("families.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("advice_type", sa.String(40), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("content", sa.Text, nullable=False),
        sa.Column("expected_impact", sa.String(500), nullable=True),
        sa.Column("expected_amount_impact", sa.Numeric(15, 2), nullable=True),
        sa.Column("action", JSONB, nullable=True),
        sa.Column("priority", sa.Integer, nullable=False, server_default="3"),
        sa.Column(
            "display_order", sa.Integer, nullable=False, server_default="0"
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.CheckConstraint(
            "advice_type IN ('reduce_category_spending', 'set_budget', "
            "'increase_saving_rate', 'review_goal_priority', "
            "'build_emergency_fund', 'diversify_investment', 'general')",
            name="ck_advice_type",
        ),
        sa.CheckConstraint(
            "priority BETWEEN 1 AND 5", name="ck_advice_priority_range"
        ),
    )
    op.create_index("ix_advice_report_id", "advice", ["report_id"])
    op.create_index("ix_advice_family_id", "advice", ["family_id"])
    op.create_index(
        "ix_advice_report_order", "advice", ["report_id", "display_order"]
    )

    # --- advice_feedback ---
    op.create_table(
        "advice_feedback",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "advice_id",
            UUID(as_uuid=True),
            sa.ForeignKey("advice.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column(
            "family_id",
            UUID(as_uuid=True),
            sa.ForeignKey("families.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "feedback_by_user_id",
            UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("decision", sa.String(20), nullable=False),
        sa.Column(
            "decision_made_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("user_notes", sa.String(500), nullable=True),
        sa.Column(
            "backtest_completed_at", sa.DateTime(timezone=True), nullable=True
        ),
        sa.Column("actual_amount_impact", sa.Numeric(15, 2), nullable=True),
        sa.Column("effectiveness_score", sa.Float, nullable=True),
        sa.Column(
            "backtest_metadata", JSONB, nullable=False, server_default="{}"
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.CheckConstraint(
            "decision IN ('accepted', 'ignored', 'dismissed')",
            name="ck_feedback_decision",
        ),
        sa.CheckConstraint(
            "effectiveness_score IS NULL OR "
            "(effectiveness_score >= 0 AND effectiveness_score <= 1)",
            name="ck_feedback_score_range",
        ),
    )
    op.create_index("ix_advice_feedback_family_id", "advice_feedback", ["family_id"])
    op.create_index(
        "ix_feedback_pending_backtest",
        "advice_feedback",
        ["decision_made_at"],
        postgresql_where=sa.text(
            "decision = 'accepted' AND backtest_completed_at IS NULL"
        ),
    )

    # --- chat_threads ---
    op.create_table(
        "chat_threads",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "family_id",
            UUID(as_uuid=True),
            sa.ForeignKey("families.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "langgraph_thread_id", sa.String(128), nullable=False, unique=True
        ),
        sa.Column("session_type", sa.String(30), nullable=False),
        sa.Column("title", sa.String(200), nullable=True),
        sa.Column(
            "message_count", sa.Integer, nullable=False, server_default="0"
        ),
        sa.Column("last_message_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "is_archived", sa.Boolean, nullable=False, server_default="false"
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "session_type IN ('analyst', 'bookkeeper', 'planner')",
            name="ck_thread_session_type",
        ),
    )
    op.create_index("ix_chat_threads_family_id", "chat_threads", ["family_id"])
    op.create_index("ix_chat_threads_user_id", "chat_threads", ["user_id"])
    op.create_index(
        "ix_chat_threads_langgraph_thread_id",
        "chat_threads",
        ["langgraph_thread_id"],
    )
    op.create_index(
        "ix_chat_threads_last_message_at", "chat_threads", ["last_message_at"]
    )
    op.create_index(
        "ix_chat_threads_deleted_at", "chat_threads", ["deleted_at"]
    )
    op.create_index(
        "ix_thread_user_recent",
        "chat_threads",
        ["user_id", "last_message_at"],
        postgresql_where=sa.text("deleted_at IS NULL"),
    )

    # --- chat_messages ---
    op.create_table(
        "chat_messages",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "thread_id",
            UUID(as_uuid=True),
            sa.ForeignKey("chat_threads.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "family_id",
            UUID(as_uuid=True),
            sa.ForeignKey("families.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("role", sa.String(20), nullable=False),
        sa.Column("content", sa.Text, nullable=False),
        sa.Column("attachments", JSONB, nullable=False, server_default="[]"),
        sa.Column("metadata_json", JSONB, nullable=False, server_default="{}"),
        sa.Column("sequence_number", sa.Integer, nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.CheckConstraint(
            "role IN ('user', 'assistant', 'tool')", name="ck_message_role"
        ),
    )
    op.create_index("ix_chat_messages_thread_id", "chat_messages", ["thread_id"])
    op.create_index("ix_chat_messages_family_id", "chat_messages", ["family_id"])
    op.create_index(
        "ix_chat_messages_created_at", "chat_messages", ["created_at"]
    )
    op.create_index(
        "ix_message_thread_sequence",
        "chat_messages",
        ["thread_id", "sequence_number"],
        unique=True,
    )
    op.create_index(
        "ix_message_thread_time",
        "chat_messages",
        ["thread_id", "created_at"],
    )


def downgrade() -> None:
    op.drop_table("chat_messages")
    op.drop_table("chat_threads")
    op.drop_table("advice_feedback")
    op.drop_table("advice")
    op.drop_table("insights")
    op.drop_table("monthly_reports")
