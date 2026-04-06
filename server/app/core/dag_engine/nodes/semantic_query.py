"""Semantic Query node — resolve metrics, JOINs from the semantic engine."""

from __future__ import annotations

from typing import Any

from app.core.semantic_engine.engine import SemanticEngine


async def handle_semantic_query(config: dict, inputs: dict, context: dict) -> dict[str, Any]:
    model_json = context.get("semantic_model_json")
    if not model_json:
        return {"error": "No semantic model in context"}

    engine = SemanticEngine(model_json)

    canonical = inputs.get("canonical_text", {})
    metric_names = canonical.get("metrics", [])
    dimensions = canonical.get("dimensions", [])

    resolved_metrics = engine.resolve_metrics(metric_names)

    # Figure out which models are needed
    required_models = set()
    for m_name, expr in resolved_metrics.items():
        for model_def in engine.model.models:
            if model_def.name in expr:
                required_models.add(model_def.name)

    join_clauses = engine.resolve_joins(list(required_models)) if len(required_models) > 1 else []

    return {
        "resolved_schema": engine.get_model_summary(),
        "metric_expressions": resolved_metrics,
        "join_clauses": join_clauses,
        "required_models": list(required_models),
    }
