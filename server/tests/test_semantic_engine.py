"""Tests for semantic engine — parsing, metric resolution, join resolution."""

import pytest
from app.core.semantic_engine.engine import SemanticEngine
from app.core.semantic_engine.model_parser import parse_semantic_model
from app.core.retrieval.reranker import rerank


SAMPLE_MODEL_JSON = {
    "models": [
        {
            "name": "orders",
            "description": "Orders table",
            "table_name": "orders",
            "columns": [
                {"name": "id", "type": "integer", "description": "Order ID"},
                {"name": "amount", "type": "decimal", "description": "Order amount"},
                {"name": "region", "type": "string", "description": "Region"},
                {"name": "customer_id", "type": "integer", "description": "Customer FK"},
                {"name": "created_at", "type": "datetime", "description": "Creation time"},
            ],
            "calculated_fields": [
                {"name": "order_year", "expression": "EXTRACT(YEAR FROM created_at)", "type": "integer"},
            ],
        },
        {
            "name": "customers",
            "description": "Customers table",
            "table_name": "customers",
            "columns": [
                {"name": "id", "type": "integer", "description": "Customer ID"},
                {"name": "name", "type": "string", "description": "Customer name"},
            ],
            "calculated_fields": [],
        },
    ],
    "metrics": [
        {
            "name": "total_revenue",
            "display_name": "总营收",
            "expression": "SUM(orders.amount)",
            "model": "orders",
            "synonyms": ["营收", "总收入", "revenue"],
        },
        {
            "name": "order_count",
            "display_name": "订单数",
            "expression": "COUNT(orders.id)",
            "model": "orders",
            "synonyms": ["订单总数"],
        },
    ],
    "relationships": [
        {
            "from": {"model": "orders", "column": "customer_id"},
            "to": {"model": "customers", "column": "id"},
            "join_type": "LEFT JOIN",
        },
    ],
}


class TestSemanticEngine:
    def test_basic_creation(self):
        engine = SemanticEngine(SAMPLE_MODEL_JSON)
        assert engine.model is not None
        assert len(engine.model.models) == 2
        assert len(engine.model.metrics) == 2

    def test_get_model_names(self):
        engine = SemanticEngine(SAMPLE_MODEL_JSON)
        names = engine.get_model_names()
        assert "orders" in names
        assert "customers" in names

    def test_resolve_metrics_by_name(self):
        engine = SemanticEngine(SAMPLE_MODEL_JSON)
        resolved = engine.resolve_metrics(["total_revenue"])
        assert "total_revenue" in resolved
        assert "SUM" in resolved["total_revenue"]

    def test_resolve_metrics_by_synonym(self):
        engine = SemanticEngine(SAMPLE_MODEL_JSON)
        resolved = engine.resolve_metrics(["营收"])
        assert "total_revenue" in resolved

    def test_resolve_unknown_metric(self):
        engine = SemanticEngine(SAMPLE_MODEL_JSON)
        resolved = engine.resolve_metrics(["nonexistent"])
        assert resolved == {} or "nonexistent" not in resolved

    def test_resolve_joins(self):
        engine = SemanticEngine(SAMPLE_MODEL_JSON)
        joins = engine.resolve_joins(["orders", "customers"])
        assert len(joins) >= 1
        join_str = " ".join(joins).upper()
        assert "JOIN" in join_str

    def test_get_model_summary(self):
        engine = SemanticEngine(SAMPLE_MODEL_JSON)
        summary = engine.get_model_summary()
        assert "orders" in summary
        assert "customers" in summary
        assert "总营收" in summary

    def test_apply_user_scope(self):
        engine = SemanticEngine(SAMPLE_MODEL_JSON)
        scoped = engine.apply_user_scope(allowed_models=["orders"])
        assert "orders" in scoped.get_model_names()


class TestParseSemanticModel:
    def test_parses_models(self):
        parsed = parse_semantic_model(SAMPLE_MODEL_JSON)
        assert len(parsed.models) == 2
        assert parsed.models[0].name == "orders"
        assert len(parsed.models[0].columns) == 5

    def test_parses_metrics(self):
        parsed = parse_semantic_model(SAMPLE_MODEL_JSON)
        assert len(parsed.metrics) == 2
        assert parsed.metrics[0].name == "total_revenue"
        assert "营收" in parsed.metrics[0].synonyms

    def test_parses_relationships(self):
        parsed = parse_semantic_model(SAMPLE_MODEL_JSON)
        assert len(parsed.relationships) == 1
        rel = parsed.relationships[0]
        assert rel.from_model == "orders"
        assert rel.to_model == "customers"

    def test_empty_model(self):
        parsed = parse_semantic_model({})
        assert len(parsed.models) == 0
        assert len(parsed.metrics) == 0


class TestReranker:
    @pytest.mark.asyncio
    async def test_sorts_by_score(self):
        candidates = [
            {"name": "a", "score": 0.3},
            {"name": "b", "score": 0.9},
            {"name": "c", "score": 0.6},
        ]
        result = await rerank("query", candidates, top_k=3)
        assert result[0]["name"] == "b"
        assert result[1]["name"] == "c"
        assert result[2]["name"] == "a"

    @pytest.mark.asyncio
    async def test_top_k_limits(self):
        candidates = [{"name": str(i), "score": i} for i in range(10)]
        result = await rerank("query", candidates, top_k=3)
        assert len(result) == 3

    @pytest.mark.asyncio
    async def test_missing_score_defaults_zero(self):
        candidates = [
            {"name": "a"},
            {"name": "b", "score": 1.0},
        ]
        result = await rerank("query", candidates, top_k=2)
        assert result[0]["name"] == "b"
