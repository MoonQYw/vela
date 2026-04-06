"""Tests for ABAC policy evaluation and SQL rewriting."""

import pytest
from app.core.permission.abac import evaluate_policy, _sql_escape
from app.core.permission.sql_rewriter import inject_row_filters, apply_column_masks


class TestSqlEscape:
    def test_no_special_chars(self):
        assert _sql_escape("hello") == "hello"

    def test_single_quote_escaped(self):
        assert _sql_escape("O'Brien") == "O''Brien"

    def test_multiple_quotes(self):
        assert _sql_escape("it's a 'test'") == "it''s a ''test''"


class TestEvaluatePolicy:
    def test_basic_policy(self):
        rules = {
            "allowed_datasources": ["ds1"],
            "row_filters": {
                "orders": ["region = ${region}"],
            },
            "column_masks": {"email": {"method": "email_mask"}},
        }
        attrs = {"region": "east"}
        result = evaluate_policy(rules, attrs)

        assert result["allowed_datasources"] == ["ds1"]
        assert result["row_filters"]["orders"] == ["region = 'east'"]
        assert result["column_masks"]["email"]["method"] == "email_mask"

    def test_list_attribute_interpolation(self):
        rules = {
            "row_filters": {
                "orders": ["dept_id IN (${departments})"],
            },
        }
        attrs = {"departments": ["d1", "d2", "d3"]}
        result = evaluate_policy(rules, attrs)

        rendered = result["row_filters"]["orders"][0]
        assert "'d1'" in rendered
        assert "'d2'" in rendered
        assert "'d3'" in rendered

    def test_sql_injection_escaped(self):
        rules = {
            "row_filters": {
                "orders": ["owner = ${username}"],
            },
        }
        attrs = {"username": "x' OR 1=1 --"}
        result = evaluate_policy(rules, attrs)
        rendered = result["row_filters"]["orders"][0]
        assert "x'' OR 1=1 --" in rendered
        assert rendered.startswith("owner = '")

    def test_no_filters(self):
        rules = {"allowed_datasources": None}
        result = evaluate_policy(rules, {})
        assert result["row_filters"] == {}
        assert result["column_masks"] == {}

    def test_multiple_placeholders_in_one_filter(self):
        rules = {
            "row_filters": {
                "orders": ["region = ${region} AND dept = ${dept}"],
            },
        }
        attrs = {"region": "east", "dept": "sales"}
        result = evaluate_policy(rules, attrs)
        rendered = result["row_filters"]["orders"][0]
        assert "'east'" in rendered
        assert "'sales'" in rendered


class TestInjectRowFilters:
    def test_no_filters_returns_original(self):
        sql = "SELECT * FROM orders"
        result = inject_row_filters(sql, {})
        assert result == sql

    def test_add_where_clause(self):
        sql = "SELECT * FROM orders"
        result = inject_row_filters(sql, {"orders": ["region = 'east'"]})
        upper = result.upper()
        assert "WHERE" in upper
        assert "REGION" in upper

    def test_add_to_existing_where(self):
        sql = "SELECT * FROM orders WHERE amount > 100"
        result = inject_row_filters(sql, {"orders": ["region = 'east'"]})
        upper = result.upper()
        assert "AND" in upper
        assert "REGION" in upper
        assert "AMOUNT" in upper

    def test_invalid_sql_returns_original(self):
        sql = "NOT SQL AT ALL"
        result = inject_row_filters(sql, {"t": ["x = 1"]})
        assert result == sql


class TestApplyColumnMasks:
    def test_no_masks_returns_original(self):
        sql = "SELECT name, email FROM users"
        result = apply_column_masks(sql, {})
        assert result == sql

    def test_redact_mask(self):
        sql = "SELECT name, email FROM users"
        result = apply_column_masks(sql, {"email": {"method": "redact"}})
        assert "REDACTED" in result.upper()

    def test_phone_mask(self):
        sql = "SELECT phone FROM users"
        result = apply_column_masks(sql, {"phone": {"method": "phone_mask"}})
        assert "CONCAT" in result.upper() or "LEFT" in result.upper()

    def test_invalid_sql_returns_original(self):
        sql = "NOT SQL"
        result = apply_column_masks(sql, {"x": {"method": "redact"}})
        assert result == sql
