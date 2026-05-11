# src/infrastructure/agents/tools/nl2sql_tool.py
"""NL2SQL tool with 3-layer safety sandbox.

S4 spike output: Claude Sonnet generates SQL; sandbox enforces hard security boundaries.
TODO(task-4.1): replace regex sandbox with sqlglot AST-based validation for robustness.
"""

import re
from uuid import UUID

# DML/DDL keywords that must never appear in LLM-generated SQL
_FORBIDDEN_KEYWORDS: frozenset[str] = frozenset(
    {
        "insert",
        "update",
        "delete",
        "drop",
        "truncate",
        "alter",
        "create",
        "replace",
        "merge",
        "call",
        "execute",
        "exec",
        "grant",
        "revoke",
        "copy",
        "vacuum",
        "analyze",
    }
)

_DEFAULT_MAX_ROWS = 100


class SqlSandboxError(ValueError):
    """Raised when generated SQL fails sandbox validation."""


def validate_select_only(sql: str) -> None:
    """Raise SqlSandboxError if SQL contains non-SELECT statements.

    Strips SQL comments before checking so that injected comments cannot bypass
    the keyword filter.
    """
    # Strip line comments (-- ...) and block comments (/* ... */)
    stripped = re.sub(r"--[^\n]*", " ", sql)
    stripped = re.sub(r"/\*.*?\*/", " ", stripped, flags=re.DOTALL)
    stripped = stripped.strip()

    if not re.match(r"(?i)^\s*SELECT\b", stripped):
        raise SqlSandboxError(
            f"Only SELECT statements are permitted. Got: {stripped[:80]!r}"
        )

    for keyword in _FORBIDDEN_KEYWORDS:
        if re.search(r"(?i)\b" + keyword + r"\b", stripped):
            raise SqlSandboxError(
                f"Forbidden keyword detected in generated SQL: {keyword!r}"
            )


def validate_family_filter(sql: str, family_id: UUID) -> None:
    """Raise SqlSandboxError if SQL does not reference family_id.

    The LLM prompt instructs the model to always include a family_id WHERE
    predicate. This layer verifies that constraint was honoured to prevent
    accidental cross-tenant data leakage.
    """
    if "family_id" not in sql.lower():
        raise SqlSandboxError(
            "Generated SQL must include a family_id filter to prevent cross-tenant leakage. "
            f"Expected family_id = '{family_id}' in WHERE clause."
        )


def inject_limit(sql: str, max_rows: int = _DEFAULT_MAX_ROWS) -> str:
    """Ensure SQL has a LIMIT clause capped at max_rows.

    If LIMIT is already present and within bounds it is kept; if it exceeds
    max_rows it is reduced. If absent it is appended.
    """
    limit_pattern = re.compile(r"(?i)\bLIMIT\s+(\d+)")
    match = limit_pattern.search(sql)

    if match:
        existing = int(match.group(1))
        if existing > max_rows:
            sql = limit_pattern.sub(f"LIMIT {max_rows}", sql)
    else:
        sql = sql.rstrip().rstrip(";") + f"\nLIMIT {max_rows}"

    return sql


def sanitize_sql(sql: str, family_id: UUID, max_rows: int = _DEFAULT_MAX_ROWS) -> str:
    """Apply all 3 sandbox layers and return safe, ready-to-execute SQL.

    Layers applied in order:
    1. SELECT-only check — rejects DML/DDL
    2. family_id filter validation — prevents cross-tenant leakage
    3. LIMIT injection — prevents unbounded result sets
    """
    validate_select_only(sql)
    validate_family_filter(sql, family_id)
    return inject_limit(sql, max_rows)


NL2SQL_SYSTEM_PROMPT = """\
You are a read-only SQL analyst for a family finance application (PostgreSQL).

HARD RULES — violation causes immediate rejection:
1. Generate only SELECT statements. Never use INSERT, UPDATE, DELETE, DROP, or any DDL/DML.
2. Every query MUST include `WHERE <table>.family_id = '{family_id}'` to scope results to
   the requesting family. Do NOT omit this filter under any circumstances.
3. Always include a LIMIT clause (default LIMIT 20 unless the user asks for more, max 100).
4. Use only the tables and columns defined in the schema provided.
5. Return only the SQL query, no explanation, no markdown fences.

Schema context will be injected by the caller.
"""

NL2SQL_USER_PROMPT_TEMPLATE = """\
Schema:
{schema}

Family ID: {family_id}

User question: {question}

Generate a safe SQL query following all hard rules above.
"""


def build_nl2sql_prompt(question: str, family_id: UUID, schema: str) -> str:
    """Return the formatted user prompt for NL2SQL generation."""
    return NL2SQL_USER_PROMPT_TEMPLATE.format(
        schema=schema,
        family_id=family_id,
        question=question,
    )
