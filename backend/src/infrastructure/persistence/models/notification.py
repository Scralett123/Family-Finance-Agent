# src/infrastructure/persistence/models/notification.py
"""ORM models for Domain 6: Notifications (2 tables; APScheduler is self-managed)."""

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, uuid7_default


class NotificationPreferenceModel(Base):
    """Per-user notification channel preferences and report schedules."""

    __tablename__ = "notification_preferences"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid7_default)

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True
    )

    enabled_channels: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        default=lambda: {"in_app": True, "email": True},
        server_default='{"in_app": true, "email": true}',
        nullable=False,
    )

    report_schedules: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        default=lambda: {
            "weekly_report": {"enabled": True, "cron": "0 8 * * 1"},
            "monthly_report": {"enabled": True, "cron": "0 8 1 * *"},
        },
        server_default=(
            '{"weekly_report": {"enabled": true, "cron": "0 8 * * 1"}, '
            '"monthly_report": {"enabled": true, "cron": "0 8 1 * *"}}'
        ),
        nullable=False,
    )

    notification_email: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )

    timezone: Mapped[str] = mapped_column(
        String(50), default="Asia/Shanghai", nullable=False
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


class NotificationModel(Base):
    """In-app notification record."""

    __tablename__ = "notifications"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid7_default)

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    family_id: Mapped[UUID] = mapped_column(
        ForeignKey("families.id", ondelete="CASCADE"), nullable=False, index=True
    )

    notification_type: Mapped[str] = mapped_column(String(40), nullable=False)

    title: Mapped[str] = mapped_column(String(200), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)

    related_resource_type: Mapped[str | None] = mapped_column(
        String(40), nullable=True
    )
    related_resource_id: Mapped[UUID | None] = mapped_column(nullable=True)

    action_url: Mapped[str | None] = mapped_column(String(512), nullable=True)

    read_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )

    __table_args__ = (
        CheckConstraint(
            "notification_type IN ('monthly_report_ready', "
            "'weekly_report_ready', 'anomaly_detected', "
            "'goal_milestone', 'goal_completed', 'budget_warning', "
            "'family_invitation', 'system')",
            name="ck_notification_type",
        ),
        Index(
            "ix_notification_unread",
            "user_id",
            "created_at",
            postgresql_where="read_at IS NULL",
        ),
    )
