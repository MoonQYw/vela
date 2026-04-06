"""Tests for SQL validation and formatting."""

import pytest
from app.core.nl2sql.sql_validate import validate_sql, format_sql


class TestValidateSQL:
    def test_simple_select(self):
        ok, err = validate_sql("SELECT id, name FROM users")
        assert ok is True
        assert err is None

    def test_select_with_where(self):
        ok, err = validate_sql("SELECT * FROM orders WHERE amount > 100")
        assert ok is True

    def test_select_with_join(self):
        ok, err = validate_sql(
            "SELECT u.name, o.amount FROM users u JOIN orders o ON u.id = o.user_id"
        )
        assert ok is True

    def test_select_with_group_by(self):
        ok, err = validate_sql(
            "SELECT region, SUM(revenue) FROM sales GROUP BY region"
        )
        assert ok is True

    def test_union_allowed(self):
        ok, err = validate_sql("SELECT 1 UNION SELECT 2")
        assert ok is True

    def test_cte_with_select_allowed(self):
        ok, err = validate_sql(
            "WITH cte AS (SELECT id FROM users) SELECT * FROM cte"
        )
        assert ok is True

    def test_drop_blocked(self):
        ok, err = validate_sql("DROP TABLE users")
        assert ok is False
        assert "Forbidden" in err

    def test_insert_blocked(self):
        ok, err = validate_sql("INSERT INTO users (name) VALUES ('test')")
        assert ok is False

    def test_update_blocked(self):
        ok, err = validate_sql("UPDATE users SET name = 'x'")
        assert ok is False

    def test_delete_blocked(self):
        ok, err = validate_sql("DELETE FROM users")
        assert ok is False

    def test_create_blocked(self):
        ok, err = validate_sql("CREATE TABLE test (id INT)")
        assert ok is False

    def test_multiple_statements_blocked(self):
        ok, err = validate_sql("SELECT 1; SELECT 2")
        assert ok is False
        assert "Expected 1 statement" in err

    def test_stacked_query_blocked(self):
        ok, err = validate_sql("SELECT 1; DROP TABLE users")
        assert ok is False

    def test_forbidden_function_pg_sleep(self):
        ok, err = validate_sql("SELECT pg_sleep(10)")
        assert ok is False
        assert "Forbidden function" in err

    def test_invalid_sql(self):
        ok, err = validate_sql("NOT VALID SQL AT ALL !!!")
        assert ok is False or err is not None

    def test_empty_string(self):
        ok, err = validate_sql("")
        assert ok is False


class TestFormatSQL:
    def test_basic_format(self):
        result = format_sql("select id,name from users where id=1")
        assert "SELECT" in result
        assert "FROM" in result

    def test_unparseable_sql_returns_something(self):
        result = format_sql(";;;")
        assert isinstance(result, str)
