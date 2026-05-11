# src/infrastructure/memory/thread_naming.py
"""LangGraph thread ID naming convention.

S5 spike output: single GlobalState sufficient for MVP; thread naming locked to
`{family_id}:{user_id}:{agent_type}` format. Supervisor routing adds ~50ms overhead.
"""

from uuid import UUID

_ANALYST = "analyst"
_PLANNER = "planner"
_BOOKKEEPER = "bookkeeper"


def analyst_thread_id(family_id: UUID, user_id: UUID) -> str:
    """Return the LangGraph thread ID for the Analyst agent."""
    return f"{family_id}:{user_id}:{_ANALYST}"


def planner_thread_id(family_id: UUID, user_id: UUID) -> str:
    """Return the LangGraph thread ID for the Planner agent."""
    return f"{family_id}:{user_id}:{_PLANNER}"


def bookkeeper_thread_id(family_id: UUID, user_id: UUID) -> str:
    """Return the LangGraph thread ID for the Bookkeeper agent."""
    return f"{family_id}:{user_id}:{_BOOKKEEPER}"


def parse_thread_id(thread_id: str) -> tuple[UUID, UUID, str]:
    """Parse a thread ID into (family_id, user_id, agent_type).

    Raises ValueError if the format is invalid.
    """
    parts = thread_id.split(":")
    # UUID v4/v7 contains 4 hyphens, so a thread_id has format:
    # <8-4-4-4-12>:<8-4-4-4-12>:<agent_type>
    # Split on last colon to extract agent_type first
    if len(parts) < 3:
        raise ValueError(f"Invalid thread_id format: {thread_id!r}")

    agent_type = parts[-1]
    # Rejoin remaining parts in case UUIDs were split further (they shouldn't be)
    remainder = ":".join(parts[:-1])
    # Split on known UUID length boundary (36 chars + colon)
    if len(remainder) < 73:  # 36 + 1 + 36
        raise ValueError(f"Invalid thread_id format: {thread_id!r}")

    family_id = UUID(remainder[:36])
    user_id = UUID(remainder[37:73])
    return family_id, user_id, agent_type
