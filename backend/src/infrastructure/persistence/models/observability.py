# src/infrastructure/persistence/models/observability.py
"""ORM models for Domain 7: Observability (2 tables)."""

from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, uuid7_default


class AuditLogModel(Base):
    """Audit trail for critical operations."""

    __tablename__ = "audit_logs"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid7_default)

    actor_user_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    family_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("families.id", ondelete="CASCADE"), nullable=True, index=True
    )

    # Naming convention: "{resource}.{verb}", e.g. "transaction.deleted"
    action: Mapped[str] = mapped_column(String(100), nullable=False, index=True)

    resource_type: Mapped[str | None] = mapped_column(
        String(40), nullable=True, index=True
    )
    resource_id: Mapped[UUID | None] = mapped_column(nullable=True, index=True)

    details: Mapped[dict[str, Any]] = mapped_column(
        JSONB, default=dict, server_default="{}", nullable=False
    )

    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(500), nullable=True)

    status: Mapped[str] = mapped_column(
        String(20), default="success", nullable=False
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('success', 'failed')", name="ck_audit_status"
        ),
        Index("ix_audit_actor_time", "actor_user_id", "created_at"),
        Index("ix_audit_family_time", "family_id", "created_at"),
        Index("ix_audit_resource", "resource_type", "resource_id", "created_at"),
    )


class AgentTraceModel(Base):
    """Lightweight agent trace copy (full detail lives in Langfuse)."""

    __tablename__ = "agent_traces"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid7_default)

    langfuse_trace_id: Mapped[str] = mapped_column(
        String(64), nullable=False, unique=True, index=True
    )

    family_id: Mapped[UUID] = mapped_column(
        ForeignKey("families.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )

    agent_name: Mapped[str] = mapped_column(String(50), nullable=False, index=True)

    trigger_type: Mapped[str] = mapped_column(String(40), nullable=False)

    related_resource_type: Mapped[str | None] = mapped_column(
        String(40), nullable=True
    )
    related_resource_id: Mapped[UUID | None] = mapped_column(nullable=True)

    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)

    input_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_cost_cny: Mapped[Decimal | None] = mapped_column(
        Numeric(10, 4), nullable=True
    )

    llm_provider: Mapped[str | None] = mapped_column(String(30), nullable=True)
    llm_model: Mapped[str | None] = mapped_column(String(100), nullable=True)

    status: Mapped[str] = mapped_column(
        String(20), default="running", nullable=False
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    tools_called: Mapped[list[Any]] = mapped_column(
        JSONB, default=list, server_default="[]", nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )

    __table_args__ = (
        CheckConstraint(
            "agent_name IN ('supervisor', 'bookkeeper', 'analyst', 'planner')",
            name="ck_trace_agent_name",
        ),
        CheckConstraint(
            "status IN ('running', 'success', 'failed', 'timeout')",
            name="ck_trace_status",
        ),
        Index(
            "ix_trace_family_agent_time",
            "family_id",
            "agent_name",
            "created_at",
        ),
    )
