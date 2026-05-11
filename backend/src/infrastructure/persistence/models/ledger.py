# src/infrastructure/persistence/models/ledger.py
"""ORM models for Domain 2: Ledger & Transactions (6 tables)."""

from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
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

_VECTOR_TYPE: Any
try:
    from pgvector.sqlalchemy import Vector

    _VECTOR_TYPE = Vector(1024)
except ImportError:
    # Allow import without pgvector installed (e.g. CI without DB)
    _VECTOR_TYPE = None


class CategoryModel(Base):
    """Transaction category (system preset or family-custom)."""

    __tablename__ = "categories"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid7_default)

    # NULL means system-wide (shared across all families)
    family_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("families.id", ondelete="CASCADE"), nullable=True, index=True
    )

    name: Mapped[str] = mapped_column(String(50), nullable=False)
    icon: Mapped[str | None] = mapped_column(String(50), nullable=True)
    color: Mapped[str | None] = mapped_column(String(20), nullable=True)

    kind: Mapped[str] = mapped_column(String(20), nullable=False)

    parent_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("categories.id", ondelete="SET NULL"), nullable=True, index=True
    )

    is_system: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Embedding for semantic deduplication (Spike S3, threshold 0.83)
    name_embedding: Mapped[list[float] | None] = mapped_column(
        _VECTOR_TYPE, nullable=True
    )

    display_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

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
            "kind IN ('expense', 'income', 'transfer')", name="ck_category_kind"
        ),
        Index(
            "ix_category_unique_name_per_family",
            "family_id",
            "name",
            "kind",
            unique=True,
            postgresql_where="deleted_at IS NULL",
        ),
    )


class AccountModel(Base):
    """Financial account (personal or family-wide)."""

    __tablename__ = "accounts"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid7_default)

    family_id: Mapped[UUID] = mapped_column(
        ForeignKey("families.id", ondelete="CASCADE"), nullable=False, index=True
    )

    scope: Mapped[str] = mapped_column(String(20), nullable=False)

    owner_user_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )

    name: Mapped[str] = mapped_column(String(100), nullable=False)
    account_type: Mapped[str] = mapped_column(String(30), nullable=False)

    currency: Mapped[str] = mapped_column(
        String(10), default="CNY", nullable=False
    )

    account_identifier: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )

    cached_balance: Mapped[Decimal] = mapped_column(
        Numeric(15, 2), default=Decimal("0.00"), nullable=False
    )
    cached_balance_updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    icon: Mapped[str | None] = mapped_column(String(50), nullable=True)
    color: Mapped[str | None] = mapped_column(String(20), nullable=True)
    display_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_archived: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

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
            "scope IN ('personal', 'family')", name="ck_account_scope"
        ),
        CheckConstraint(
            "account_type IN ('cash', 'bank', 'credit_card', "
            "'alipay', 'wechat', 'other')",
            name="ck_account_type",
        ),
        CheckConstraint(
            "(scope = 'family') OR "
            "(scope = 'personal' AND owner_user_id IS NOT NULL)",
            name="ck_account_personal_must_have_owner",
        ),
        Index(
            "ix_account_family_scope",
            "family_id",
            "scope",
            postgresql_where="deleted_at IS NULL",
        ),
    )


class TransactionModel(Base):
    """Core transaction record — the most important table in the system."""

    __tablename__ = "transactions"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid7_default)

    family_id: Mapped[UUID] = mapped_column(
        ForeignKey("families.id", ondelete="CASCADE"), nullable=False, index=True
    )

    scope: Mapped[str] = mapped_column(String(20), nullable=False)

    owner_user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )

    account_id: Mapped[UUID] = mapped_column(
        ForeignKey("accounts.id", ondelete="RESTRICT"), nullable=False, index=True
    )

    amount: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    currency: Mapped[str] = mapped_column(
        String(10), default="CNY", nullable=False
    )

    category_id: Mapped[UUID] = mapped_column(
        ForeignKey("categories.id", ondelete="RESTRICT"), nullable=False, index=True
    )

    transaction_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )

    description: Mapped[str | None] = mapped_column(String(500), nullable=True)
    merchant: Mapped[str | None] = mapped_column(
        String(200), nullable=True, index=True
    )

    is_internal_transfer: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )

    transfer_to_account_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("accounts.id", ondelete="RESTRICT"), nullable=True
    )

    source: Mapped[str] = mapped_column(String(30), nullable=False)

    extraction_confidence: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )
    user_confirmed: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False
    )

    source_image_path: Mapped[str | None] = mapped_column(
        String(512), nullable=True
    )

    metadata_json: Mapped[dict[str, Any]] = mapped_column(
        JSONB, default=dict, server_default="{}", nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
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
            "scope IN ('personal', 'family')", name="ck_transaction_scope"
        ),
        CheckConstraint(
            "source IN ('text', 'voice', 'image', 'csv_import', 'manual')",
            name="ck_transaction_source",
        ),
        CheckConstraint(
            "(transfer_to_account_id IS NULL) OR "
            "(transfer_to_account_id != account_id)",
            name="ck_transaction_transfer_different_account",
        ),
        CheckConstraint(
            "extraction_confidence IS NULL OR "
            "(extraction_confidence >= 0 AND extraction_confidence <= 1)",
            name="ck_transaction_confidence_range",
        ),
        Index(
            "ix_transaction_family_time",
            "family_id",
            "transaction_time",
            postgresql_where="deleted_at IS NULL",
        ),
        Index(
            "ix_transaction_owner_time",
            "owner_user_id",
            "transaction_time",
            postgresql_where="deleted_at IS NULL",
        ),
        Index(
            "ix_transaction_family_aggregable",
            "family_id",
            "transaction_time",
            "category_id",
            postgresql_where=(
                "deleted_at IS NULL AND is_internal_transfer = false"
            ),
        ),
        Index(
            "ix_transaction_dedup_lookup",
            "family_id",
            "amount",
            "transaction_time",
            postgresql_where="deleted_at IS NULL",
        ),
        Index(
            "ix_transaction_merchant",
            "family_id",
            "merchant",
            "transaction_time",
            postgresql_where="deleted_at IS NULL AND merchant IS NOT NULL",
        ),
    )


class TransactionTagModel(Base):
    """Transaction ↔ tag many-to-many (composite PK)."""

    __tablename__ = "transaction_tags"

    transaction_id: Mapped[UUID] = mapped_column(
        ForeignKey("transactions.id", ondelete="CASCADE"), primary_key=True
    )
    tag: Mapped[str] = mapped_column(String(50), primary_key=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (Index("ix_transaction_tag_lookup", "tag"),)


class CategoryCorrectionModel(Base):
    """User correction of agent-assigned category (feedback loop)."""

    __tablename__ = "category_corrections"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid7_default)

    transaction_id: Mapped[UUID] = mapped_column(
        ForeignKey("transactions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    family_id: Mapped[UUID] = mapped_column(
        ForeignKey("families.id", ondelete="CASCADE"), nullable=False, index=True
    )
    corrected_by_user_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    original_category_id: Mapped[UUID] = mapped_column(
        ForeignKey("categories.id", ondelete="RESTRICT"), nullable=False
    )
    corrected_category_id: Mapped[UUID] = mapped_column(
        ForeignKey("categories.id", ondelete="RESTRICT"), nullable=False
    )

    original_input: Mapped[str] = mapped_column(String(500), nullable=False)
    original_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class DedupDecisionModel(Base):
    """Deduplication decision audit (records only when dialog was shown)."""

    __tablename__ = "dedup_decisions"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid7_default)

    family_id: Mapped[UUID] = mapped_column(
        ForeignKey("families.id", ondelete="CASCADE"), nullable=False, index=True
    )
    triggered_by_user_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    candidate_amount: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    candidate_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    candidate_merchant: Mapped[str | None] = mapped_column(
        String(200), nullable=True
    )

    matched_transaction_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("transactions.id", ondelete="SET NULL"), nullable=True
    )

    user_decision: Mapped[str] = mapped_column(String(30), nullable=False)

    resulting_transaction_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("transactions.id", ondelete="SET NULL"), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "user_decision IN ('skip', 'add_anyway', 'mark_internal_transfer')",
            name="ck_dedup_decision",
        ),
    )
