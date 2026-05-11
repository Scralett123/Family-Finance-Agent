# alembic/versions/007_observability_domain.py
"""observability domain: audit_logs, agent_traces"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB, UUID

revision = "007"
down_revision = "006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # --- audit_logs ---
    op.create_table(
        "audit_logs",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "actor_user_id",
            UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "family_id",
            UUID(as_uuid=True),
            sa.ForeignKey("families.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column("action", sa.String(100), nullable=False),
        sa.Column("resource_type", sa.String(40), nullable=True),
        sa.Column("resource_id", UUID(as_uuid=True), nullable=True),
        sa.Column("details", JSONB, nullable=False, server_default="{}"),
        sa.Column("ip_address", sa.String(45), nullable=True),
        sa.Column("user_agent", sa.String(500), nullable=True),
        sa.Column(
            "status", sa.String(20), nullable=False, server_default="success"
        ),
        sa.Column("error_message", sa.Text, nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.CheckConstraint(
            "status IN ('success', 'failed')", name="ck_audit_status"
        ),
    )
    op.create_index("ix_audit_logs_actor_user_id", "audit_logs", ["actor_user_id"])
    op.create_index("ix_audit_logs_family_id", "audit_logs", ["family_id"])
    op.create_index("ix_audit_logs_action", "audit_logs", ["action"])
    op.create_index("ix_audit_logs_resource_type", "audit_logs", ["resource_type"])
    op.create_index("ix_audit_logs_resource_id", "audit_logs", ["resource_id"])
    op.create_index("ix_audit_logs_created_at", "audit_logs", ["created_at"])
    op.create_index(
        "ix_audit_actor_time", "audit_logs", ["actor_user_id", "created_at"]
    )
    op.create_index(
        "ix_audit_family_time", "audit_logs", ["family_id", "created_at"]
    )
    op.create_index(
        "ix_audit_resource",
        "audit_logs",
        ["resource_type", "resource_id", "created_at"],
    )

    # --- agent_traces ---
    op.create_table(
        "agent_traces",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "langfuse_trace_id", sa.String(64), nullable=False, unique=True
        ),
        sa.Column(
            "family_id",
            UUID(as_uuid=True),
            sa.ForeignKey("families.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("agent_name", sa.String(50), nullable=False),
        sa.Column("trigger_type", sa.String(40), nullable=False),
        sa.Column("related_resource_type", sa.String(40), nullable=True),
        sa.Column("related_resource_id", UUID(as_uuid=True), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("latency_ms", sa.Integer, nullable=True),
        sa.Column(
            "input_tokens", sa.Integer, nullable=False, server_default="0"
        ),
        sa.Column(
            "output_tokens", sa.Integer, nullable=False, server_default="0"
        ),
        sa.Column("total_cost_cny", sa.Numeric(10, 4), nullable=True),
        sa.Column("llm_provider", sa.String(30), nullable=True),
        sa.Column("llm_model", sa.String(100), nullable=True),
        sa.Column(
            "status", sa.String(20), nullable=False, server_default="running"
        ),
        sa.Column("error_message", sa.Text, nullable=True),
        sa.Column("tools_called", JSONB, nullable=False, server_default="[]"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.CheckConstraint(
            "agent_name IN ('supervisor', 'bookkeeper', 'analyst', 'planner')",
            name="ck_trace_agent_name",
        ),
        sa.CheckConstraint(
            "status IN ('running', 'success', 'failed', 'timeout')",
            name="ck_trace_status",
        ),
    )
    op.create_index(
        "ix_agent_traces_langfuse_trace_id",
        "agent_traces",
        ["langfuse_trace_id"],
    )
    op.create_index("ix_agent_traces_family_id", "agent_traces", ["family_id"])
    op.create_index("ix_agent_traces_user_id", "agent_traces", ["user_id"])
    op.create_index("ix_agent_traces_agent_name", "agent_traces", ["agent_name"])
    op.create_index("ix_agent_traces_created_at", "agent_traces", ["created_at"])
    op.create_index(
        "ix_trace_family_agent_time",
        "agent_traces",
        ["family_id", "agent_name", "created_at"],
    )


def downgrade() -> None:
    op.drop_table("agent_traces")
    op.drop_table("audit_logs")
