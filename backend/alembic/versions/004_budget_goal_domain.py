# alembic/versions/004_budget_goal_domain.py
"""budget and goal domain: budgets, goals, goal_allocations, goal_contributions"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB, UUID

revision = "004"
down_revision = "003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # --- budgets ---
    op.create_table(
        "budgets",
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
        sa.Column(
            "category_id",
            UUID(as_uuid=True),
            sa.ForeignKey("categories.id", ondelete="RESTRICT"),
            nullable=True,
        ),
        sa.Column("period_type", sa.String(20), nullable=False),
        sa.Column("period_year", sa.Integer, nullable=False),
        sa.Column("period_month", sa.Integer, nullable=False),
        sa.Column("amount", sa.Numeric(15, 2), nullable=False),
        sa.Column(
            "source", sa.String(20), nullable=False, server_default="manual"
        ),
        sa.Column("notes", sa.String(500), nullable=True),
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
            "scope IN ('personal', 'family')", name="ck_budget_scope"
        ),
        sa.CheckConstraint(
            "period_type IN ('monthly', 'weekly')", name="ck_budget_period_type"
        ),
        sa.CheckConstraint(
            "source IN ('manual', 'rolled_over', 'agent_suggested')",
            name="ck_budget_source",
        ),
        sa.CheckConstraint("amount > 0", name="ck_budget_amount_positive"),
        sa.CheckConstraint(
            "(scope = 'family') OR "
            "(scope = 'personal' AND owner_user_id IS NOT NULL)",
            name="ck_budget_personal_must_have_owner",
        ),
        sa.CheckConstraint(
            "period_month >= 1 AND period_month <= 12",
            name="ck_budget_month_range",
        ),
    )
    op.create_index("ix_budgets_family_id", "budgets", ["family_id"])
    op.create_index("ix_budgets_owner_user_id", "budgets", ["owner_user_id"])
    op.create_index("ix_budgets_category_id", "budgets", ["category_id"])
    op.create_index("ix_budgets_deleted_at", "budgets", ["deleted_at"])
    op.create_index(
        "ix_budget_unique_per_period",
        "budgets",
        ["family_id", "scope", "owner_user_id", "category_id", "period_year", "period_month"],
        unique=True,
        postgresql_where=sa.text("deleted_at IS NULL"),
    )
    op.create_index(
        "ix_budget_period_lookup",
        "budgets",
        ["family_id", "period_year", "period_month"],
        postgresql_where=sa.text("deleted_at IS NULL"),
    )

    # --- goals ---
    op.create_table(
        "goals",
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
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("description", sa.String(1000), nullable=True),
        sa.Column("goal_type", sa.String(30), nullable=False),
        sa.Column("target_amount", sa.Numeric(15, 2), nullable=False),
        sa.Column(
            "current_amount",
            sa.Numeric(15, 2),
            nullable=False,
            server_default="0.00",
        ),
        sa.Column(
            "current_amount_updated_at", sa.DateTime(timezone=True), nullable=True
        ),
        sa.Column("target_date", sa.Date, nullable=True),
        sa.Column(
            "priority", sa.Integer, nullable=False, server_default="3"
        ),
        sa.Column(
            "allocation_weight", sa.Integer, nullable=False, server_default="10"
        ),
        sa.Column("status", sa.String(20), nullable=False, server_default="active"),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("icon", sa.String(50), nullable=True),
        sa.Column("color", sa.String(20), nullable=True),
        sa.Column("display_order", sa.Integer, nullable=False, server_default="0"),
        sa.Column("metadata_json", JSONB, nullable=False, server_default="{}"),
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
        sa.CheckConstraint("scope IN ('personal', 'family')", name="ck_goal_scope"),
        sa.CheckConstraint(
            "goal_type IN ('wish', 'short_term_saving', "
            "'long_term_saving', 'emergency_fund')",
            name="ck_goal_type",
        ),
        sa.CheckConstraint(
            "status IN ('active', 'paused', 'completed', 'abandoned')",
            name="ck_goal_status",
        ),
        sa.CheckConstraint("target_amount > 0", name="ck_goal_target_positive"),
        sa.CheckConstraint(
            "current_amount >= 0", name="ck_goal_current_non_negative"
        ),
        sa.CheckConstraint(
            "priority BETWEEN 1 AND 5", name="ck_goal_priority_range"
        ),
        sa.CheckConstraint(
            "allocation_weight > 0", name="ck_goal_weight_positive"
        ),
        sa.CheckConstraint(
            "(scope = 'family') OR "
            "(scope = 'personal' AND owner_user_id IS NOT NULL)",
            name="ck_goal_personal_must_have_owner",
        ),
    )
    op.create_index("ix_goals_family_id", "goals", ["family_id"])
    op.create_index("ix_goals_owner_user_id", "goals", ["owner_user_id"])
    op.create_index("ix_goals_deleted_at", "goals", ["deleted_at"])
    op.create_index(
        "ix_goal_family_active",
        "goals",
        ["family_id", "status"],
        postgresql_where=sa.text("deleted_at IS NULL AND status = 'active'"),
    )

    # --- goal_allocations ---
    op.create_table(
        "goal_allocations",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "family_id",
            UUID(as_uuid=True),
            sa.ForeignKey("families.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "triggered_by_user_id",
            UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("source_amount", sa.Numeric(15, 2), nullable=False),
        sa.Column("source_type", sa.String(30), nullable=False),
        sa.Column(
            "source_transaction_id",
            UUID(as_uuid=True),
            sa.ForeignKey("transactions.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("strategy", sa.String(30), nullable=False),
        sa.Column(
            "strategy_snapshot", JSONB, nullable=False, server_default="{}"
        ),
        sa.Column("notes", sa.String(500), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("reverted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "reverted_by_user_id",
            UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.CheckConstraint(
            "source_type IN ('manual', 'budget_surplus', 'income', 'windfall')",
            name="ck_allocation_source_type",
        ),
        sa.CheckConstraint(
            "strategy IN ('proportional', 'priority', "
            "'date_driven', 'manual_override')",
            name="ck_allocation_strategy",
        ),
        sa.CheckConstraint(
            "source_amount > 0", name="ck_allocation_amount_positive"
        ),
    )
    op.create_index(
        "ix_goal_allocations_family_id", "goal_allocations", ["family_id"]
    )
    op.create_index(
        "ix_allocation_family_time",
        "goal_allocations",
        ["family_id", "created_at"],
        postgresql_where=sa.text("reverted_at IS NULL"),
    )

    # --- goal_contributions ---
    op.create_table(
        "goal_contributions",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "goal_id",
            UUID(as_uuid=True),
            sa.ForeignKey("goals.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "family_id",
            UUID(as_uuid=True),
            sa.ForeignKey("families.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "allocation_id",
            UUID(as_uuid=True),
            sa.ForeignKey("goal_allocations.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column(
            "transaction_id",
            UUID(as_uuid=True),
            sa.ForeignKey("transactions.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("amount", sa.Numeric(15, 2), nullable=False),
        sa.Column("contribution_type", sa.String(30), nullable=False),
        sa.Column("notes", sa.String(500), nullable=True),
        sa.Column(
            "created_by_user_id",
            UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.CheckConstraint(
            "contribution_type IN ('deposit', 'withdraw', "
            "'adjustment', 'completion_release')",
            name="ck_contribution_type",
        ),
    )
    op.create_index(
        "ix_goal_contributions_goal_id", "goal_contributions", ["goal_id"]
    )
    op.create_index(
        "ix_goal_contributions_family_id", "goal_contributions", ["family_id"]
    )
    op.create_index(
        "ix_goal_contributions_allocation_id",
        "goal_contributions",
        ["allocation_id"],
    )
    op.create_index(
        "ix_contribution_goal_time",
        "goal_contributions",
        ["goal_id", "created_at"],
    )
    op.create_index(
        "ix_contribution_family_time",
        "goal_contributions",
        ["family_id", "created_at"],
    )
    op.create_index(
        "ix_goal_contributions_created_at",
        "goal_contributions",
        ["created_at"],
    )


def downgrade() -> None:
    op.drop_table("goal_contributions")
    op.drop_table("goal_allocations")
    op.drop_table("goals")
    op.drop_table("budgets")
