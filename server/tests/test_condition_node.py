"""Tests for the condition node handler."""

import pytest
from app.core.dag_engine.nodes.condition import handle_condition


class TestConditionNode:
    @pytest.mark.asyncio
    async def test_true_condition(self):
        result = await handle_condition(
            config={"condition_expr": "x > 0"},
            inputs={"x": 5},
            context={},
        )
        assert result["result"] is True
        assert result["branch"] == "true"

    @pytest.mark.asyncio
    async def test_false_condition(self):
        result = await handle_condition(
            config={"condition_expr": "x > 10"},
            inputs={"x": 5},
            context={},
        )
        assert result["result"] is False
        assert result["branch"] == "false"

    @pytest.mark.asyncio
    async def test_string_comparison(self):
        result = await handle_condition(
            config={"condition_expr": "intent == 'data_query'"},
            inputs={"intent": "data_query"},
            context={},
        )
        assert result["result"] is True

    @pytest.mark.asyncio
    async def test_default_expression(self):
        result = await handle_condition(
            config={},
            inputs={},
            context={},
        )
        assert result["result"] is True

    @pytest.mark.asyncio
    async def test_invalid_expression_defaults_true(self):
        result = await handle_condition(
            config={"condition_expr": "invalid!!! @@@ syntax"},
            inputs={},
            context={},
        )
        assert result["result"] is True

    @pytest.mark.asyncio
    async def test_dangerous_expression_safe(self):
        result = await handle_condition(
            config={"condition_expr": "__import__('os')"},
            inputs={},
            context={},
        )
        assert result["result"] is True
