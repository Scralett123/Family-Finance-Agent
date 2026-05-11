# src/infrastructure/persistence/models/base.py
"""Declarative base and shared helpers for all ORM models."""

from uuid import UUID

from sqlalchemy.orm import DeclarativeBase


def uuid7_default() -> UUID:
    try:
        from uuid6 import uuid7  # noqa: PLC0415

        return uuid7()
    except ImportError:
        from uuid import uuid4  # noqa: PLC0415

        return uuid4()


class Base(DeclarativeBase):
    """Shared declarative base for all SQLAlchemy ORM models."""

    pass
