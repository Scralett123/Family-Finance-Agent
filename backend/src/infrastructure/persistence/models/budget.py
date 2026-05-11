# src/infrastructure/persistence/models/budget.py
"""ORM models for Domain 3: Budgets (1 table)."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, uuid7_default


class BudgetModel(Base):
    """Monthly budget per family / personal scope."""

    __tablename__ = "budgets"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid7_default)

    family_id: Mapped[UUID] = mapped_column(
        ForeignKey("families.id", ondelete="CASCADE"), nullable=False, index=True
    )

    scope: Mapped[str] = mapped_column(String(20), nullable=False)

    owner_user_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True
    )

    # NULL means aggregate budget (no specific category)
    category_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("categories.id", ondelete="RESTRICT"), nullable=True, index=True
    )

    period_type: Mapped[str] = mapped_column(String(20), nullable=False)
    period_year: Mapped[int] = mapped_column(Integer, nullable=False)
    period_month: Mapped[int] = mapped_column(Integer, nullable=False)

    amount: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)

    source: Mapped[str] = mapped_column(
        String(20), default="manual", nullable=False
    )

    notes: Mapped[str | None] = mapped_column(String(500), nullable=True)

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
        CheckConstraint(
            "scope IN ('personal', 'family')", name="ck_budget_scope"
        ),
        CheckConstraint(
            "period_type IN ('monthly', 'weekly')", name="ck_budget_period_type"
        ),
        CheckConstraint(
            "source IN ('manual', 'rolled_over', 'agent_suggested')",
            name="ck_budget_source",
        ),
        CheckConstraint("amount > 0", name="ck_budget_amount_positive"),
        CheckConstraint(
            "(scope = 'family') OR "
            "(scope = 'personal' AND owner_user_id IS NOT NULL)",
            name="ck_budget_personal_must_have_owner",
        ),
        CheckConstraint(
            "period_month >= 1 AND period_month <= 12",
            name="ck_budget_month_range",
        ),
        Index(
            "ix_budget_unique_per_period",
            "family_id",
            "scope",
            "owner_user_id",
            "category_id",
            "period_year",
            "period_month",
            unique=True,
            postgresql_where="deleted_at IS NULL",
        ),
        Index(
            "ix_budget_period_lookup",
            "family_id",
            "period_year",
            "period_month",
            postgresql_where="deleted_at IS NULL",
        ),
    )
