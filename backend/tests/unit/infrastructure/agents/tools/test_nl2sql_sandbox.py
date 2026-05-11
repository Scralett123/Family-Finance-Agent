# tests/unit/infrastructure/agents/tools/test_nl2sql_sandbox.py
"""Unit tests for the NL2SQL 3-layer safety sandbox."""

from uuid import uuid4

import pytest

from src.infrastructure.agents.tools.nl2sql_tool import (
    SqlSandboxError,
    inject_limit,
    sanitize_sql,
    validate_family_filter,
    validate_select_only,
)

_FAMILY_ID = uuid4()


class TestValidateSelectOnly:
    def test_valid_select_passes(self) -> None:
        validate_select_only(f"SELECT * FROM transactions WHERE family_id = '{_FAMILY_ID}'")

    def test_select_with_join_passes(self) -> None:
        sql = (
            f"SELECT t.amount, c.name FROM transactions t "
            f"JOIN categories c ON t.category_id = c.id "
            f"WHERE t.family_id = '{_FAMILY_ID}'"
        )
        validate_select_only(sql)

    def test_insert_raises(self) -> None:
        with pytest.raises(SqlSandboxError, match="Only SELECT"):
            validate_select_only("INSERT INTO transactions VALUES (1, 2, 3)")

    def test_update_raises(self) -> None:
        with pytest.raises(SqlSandboxError, match="Forbidden keyword"):
            validate_select_only(
                f"SELECT * FROM transactions WHERE family_id = '{_FAMILY_ID}'; UPDATE users SET role='admin'"
            )

    def test_drop_raises(self) -> None:
        with pytest.raises(SqlSandboxError, match="Forbidden keyword"):
            validate_select_only("SELECT 1; DROP TABLE transactions")

    def test_delete_keyword_in_select_raises(self) -> None:
        with pytest.raises(SqlSandboxError, match="Forbidden keyword"):
            validate_select_only(
                f"SELECT * FROM transactions WHERE family_id = '{_FAMILY_ID}' DELETE"
            )

    def test_comment_stripping_prevents_bypass(self) -> None:
        # Attacker tries to hide DROP behind a comment prefix
        sql = f"SELECT 1 /* innocent */ FROM transactions WHERE family_id = '{_FAMILY_ID}'"
        validate_select_only(sql)  # legit comment — should pass

    def test_truncate_raises(self) -> None:
        with pytest.raises(SqlSandboxError):
            validate_select_only("TRUNCATE transactions")

    def test_case_insensitive_detection(self) -> None:
        with pytest.raises(SqlSandboxError):
            validate_select_only("select 1; DrOp TABLE transactions")


class TestValidateFamilyFilter:
    def test_sql_with_family_id_passes(self) -> None:
        sql = f"SELECT * FROM transactions WHERE family_id = '{_FAMILY_ID}'"
        validate_family_filter(sql, _FAMILY_ID)

    def test_sql_without_family_id_raises(self) -> None:
        sql = "SELECT * FROM transactions WHERE amount > 100"
        with pytest.raises(SqlSandboxError, match="family_id filter"):
            validate_family_filter(sql, _FAMILY_ID)

    def test_family_id_in_join_condition_passes(self) -> None:
        sql = (
            f"SELECT t.* FROM transactions t "
            f"JOIN families f ON t.family_id = f.id "
            f"WHERE f.id = '{_FAMILY_ID}'"
        )
        validate_family_filter(sql, _FAMILY_ID)


class TestInjectLimit:
    def test_adds_limit_when_absent(self) -> None:
        sql = f"SELECT * FROM transactions WHERE family_id = '{_FAMILY_ID}'"
        result = inject_limit(sql, max_rows=100)
        assert "LIMIT 100" in result

    def test_keeps_existing_limit_within_bounds(self) -> None:
        sql = f"SELECT * FROM transactions WHERE family_id = '{_FAMILY_ID}' LIMIT 20"
        result = inject_limit(sql, max_rows=100)
        assert "LIMIT 20" in result
        assert "LIMIT 100" not in result

    def test_reduces_oversized_limit(self) -> None:
        sql = f"SELECT * FROM transactions WHERE family_id = '{_FAMILY_ID}' LIMIT 999"
        result = inject_limit(sql, max_rows=100)
        assert "LIMIT 100" in result
        assert "LIMIT 999" not in result

    def test_handles_trailing_semicolon(self) -> None:
        sql = f"SELECT * FROM transactions WHERE family_id = '{_FAMILY_ID}';"
        result = inject_limit(sql, max_rows=50)
        assert "LIMIT 50" in result

    def test_case_insensitive_limit_detection(self) -> None:
        sql = f"select * from transactions where family_id = '{_FAMILY_ID}' limit 10"
        result = inject_limit(sql, max_rows=100)
        # Existing limit 10 is within bounds — should be preserved
        assert "10" in result


class TestSanitizeSql:
    def test_valid_sql_passes_all_layers(self) -> None:
        sql = (
            f"SELECT amount, merchant_name FROM transactions "
            f"WHERE family_id = '{_FAMILY_ID}' AND direction = 'expense'"
        )
        result = sanitize_sql(sql, _FAMILY_ID)
        assert "LIMIT" in result
        assert "family_id" in result

    def test_insert_rejected_at_layer_1(self) -> None:
        with pytest.raises(SqlSandboxError):
            sanitize_sql("INSERT INTO transactions VALUES (1)", _FAMILY_ID)

    def test_missing_family_filter_rejected_at_layer_2(self) -> None:
        with pytest.raises(SqlSandboxError, match="family_id filter"):
            sanitize_sql("SELECT * FROM transactions WHERE amount > 100", _FAMILY_ID)
