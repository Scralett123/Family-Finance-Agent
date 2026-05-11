# src/infrastructure/persistence/models/memory.py
"""ORM models for Domain 8: Memory System (3 tables, V1.5 schema placeholder)."""

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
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
    _VECTOR_TYPE = None


class MemoryEventModel(Base):
    """Episodic memory — V1.5 placeholder (schema pre-created in MVP migration)."""

    __tablename__ = "memory_events"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid7_default)

    family_id: Mapped[UUID] = mapped_column(
        ForeignKey("families.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True
    )

    event_type: Mapped[str] = mapped_column(String(40), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)

    embedding: Mapped[list[float] | None] = mapped_column(
        _VECTOR_TYPE, nullable=True
    )

    importance: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)

    related_resource_type: Mapped[str | None] = mapped_column(
        String(40), nullable=True
    )
    related_resource_id: Mapped[UUID | None] = mapped_column(nullable=True)

    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "event_type IN ('milestone', 'anomaly', 'decision', 'preference_change')",
            name="ck_memory_event_type",
        ),
        CheckConstraint(
            "importance >= 0 AND importance <= 1",
            name="ck_memory_importance_range",
        ),
        Index("ix_memory_event_family_time", "family_id", "occurred_at"),
    )


class UserProfileModel(Base):
    """Semantic memory — user behaviour profile, V1.5 placeholder."""

    __tablename__ = "user_profiles"

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )

    consumption_habits: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    saving_pattern: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)

    risk_preference: Mapped[str | None] = mapped_column(String(30), nullable=True)

    preferred_communication: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)

    last_updated_by_agent: Mapped[str | None] = mapped_column(
        String(50), nullable=True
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


class PerceptualTraceModel(Base):
    """Perceptual memory — multimodal media traces, V1.5 placeholder."""

    __tablename__ = "perceptual_traces"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid7_default)

    family_id: Mapped[UUID] = mapped_column(
        ForeignKey("families.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )

    media_type: Mapped[str] = mapped_column(String(20), nullable=False)
    file_path: Mapped[str] = mapped_column(String(512), nullable=False)
    file_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    file_size_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    mime_type: Mapped[str | None] = mapped_column(String(100), nullable=True)

    description: Mapped[str] = mapped_column(Text, nullable=False)

    embedding: Mapped[list[float] | None] = mapped_column(
        _VECTOR_TYPE, nullable=True
    )

    related_resource_type: Mapped[str | None] = mapped_column(
        String(40), nullable=True
    )
    related_resource_id: Mapped[UUID | None] = mapped_column(nullable=True)

    captured_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True
    )

    __table_args__ = (
        CheckConstraint(
            "media_type IN ('image', 'voice', 'document')",
            name="ck_perceptual_media_type",
        ),
        Index(
            "ix_perceptual_hash",
            "family_id",
            "file_hash",
            postgresql_where="deleted_at IS NULL",
        ),
    )
