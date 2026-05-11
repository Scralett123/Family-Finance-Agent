# src/infrastructure/persistence/models/goal.py
"""ORM models for Domain 4: Savings & Goals (3 tables)."""

from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, uuid7_default


class GoalModel(Base):
    """Savings goal (wish / short-term / long-term / emergency fund)."""

    __tablename__ = "goals"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid7_default)

    family_id: Mapped[UUID] = mapped_column(
        ForeignKey("families.id", ondelete="CASCADE"), nullable=False, index=True
    )

    scope: Mapped[str] = mapped_column(String(20), nullable=False)
    owner_user_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True
    )

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(String(1000), nullable=True)

    goal_type: Mapped[str] = mapped_column(String(30), nullable=False)

    target_amount: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)

    # Cached current balance (updated on each contribution)
    current_amount: Mapped[Decimal] = mapped_column(
        Numeric(15, 2), default=Decimal("0.00"), nullable=False
    )
    current_amount_updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    target_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    priority: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    allocation_weight: Mapped[int] = mapped_column(Integer, default=10, nullable=False)

    status: Mapped[str] = mapped_column(
        String(20), default="active", nullable=False
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    icon: Mapped[str | None] = mapped_column(String(50), nullable=True)
    color: Mapped[str | None] = mapped_column(String(20), nullable=True)
    display_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    metadata_json: Mapped[dict[str, Any]] = mapped_column(
        JSONB, default=dict, server_default="{}", nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True
    )

    __table_args__ = (
        CheckConstraint("scope IN ('personal', 'family')", name="ck_goal_scope"),
        CheckConstraint(
            "goal_type IN ('wish', 'short_term_saving', "
            "'long_term_saving', 'emergency_fund')",
            name="ck_goal_type",
        ),
        CheckConstraint(
            "status IN ('active', 'paused', 'completed', 'abandoned')",
            name="ck_goal_status",
        ),
        CheckConstraint("target_amount > 0", name="ck_goal_target_positive"),
        CheckConstraint(
            "current_amount >= 0", name="ck_goal_current_non_negative"
        ),
        CheckConstraint(
            "priority BETWEEN 1 AND 5", name="ck_goal_priority_range"
        ),
        CheckConstraint(
            "allocation_weight > 0", name="ck_goal_weight_positive"
        ),
        CheckConstraint(
            "(scope = 'family') OR "
            "(scope = 'personal' AND owner_user_id IS NOT NULL)",
            name="ck_goal_personal_must_have_owner",
        ),
        Index(
            "ix_goal_family_active",
            "family_id",
            "status",
            postgresql_where="deleted_at IS NULL AND status = 'active'",
        ),
    )


class GoalAllocationModel(Base):
    """Single allocation batch (one saving event → N goals)."""

    __tablename__ = "goal_allocations"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid7_default)

    family_id: Mapped[UUID] = mapped_column(
        ForeignKey("families.id", ondelete="CASCADE"), nullable=False, index=True
    )

    triggered_by_user_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    source_amount: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)

    source_type: Mapped[str] = mapped_column(String(30), nullable=False)

    source_transaction_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("transactions.id", ondelete="SET NULL"), nullable=True
    )

    strategy: Mapped[str] = mapped_column(String(30), nullable=False)

    # Snapshot of weights at allocation time (for historical replay)
    strategy_snapshot: Mapped[dict[str, Any]] = mapped_column(
        JSONB, default=dict, server_default="{}", nullable=False
    )

    notes: Mapped[str | None] = mapped_column(String(500), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    reverted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    reverted_by_user_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    __table_args__ = (
        CheckConstraint(
            "source_type IN ('manual', 'budget_surplus', 'income', 'windfall')",
            name="ck_allocation_source_type",
        ),
        CheckConstraint(
            "strategy IN ('proportional', 'priority', "
            "'date_driven', 'manual_override')",
            name="ck_allocation_strategy",
        ),
        CheckConstraint(
            "source_amount > 0", name="ck_allocation_amount_positive"
        ),
        Index(
            "ix_allocation_family_time",
            "family_id",
            "created_at",
            postgresql_where="reverted_at IS NULL",
        ),
    )


class GoalContributionModel(Base):
    """Single contribution flow record for a goal."""

    __tablename__ = "goal_contributions"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid7_default)

    goal_id: Mapped[UUID] = mapped_column(
        ForeignKey("goals.id", ondelete="CASCADE"), nullable=False, index=True
    )

    # Redundant for query performance (avoid JOIN to goals)
    family_id: Mapped[UUID] = mapped_column(
        ForeignKey("families.id", ondelete="CASCADE"), nullable=False, index=True
    )

    allocation_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("goal_allocations.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )

    transaction_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("transactions.id", ondelete="SET NULL"), nullable=True
    )

    amount: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)

    contribution_type: Mapped[str] = mapped_column(String(30), nullable=False)

    notes: Mapped[str | None] = mapped_column(String(500), nullable=True)

    created_by_user_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )

    __table_args__ = (
        CheckConstraint(
            "contribution_type IN ('deposit', 'withdraw', "
            "'adjustment', 'completion_release')",
            name="ck_contribution_type",
        ),
        Index("ix_contribution_goal_time", "goal_id", "created_at"),
        Index("ix_contribution_family_time", "family_id", "created_at"),
    )
