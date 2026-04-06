"""Allowlist: filter visible models/columns/metrics based on user permissions."""

from __future__ import annotations

from app.core.semantic_engine.model_parser import ParsedSemanticModel, ModelDef, MetricDef


def apply_allowlist(
    model: ParsedSemanticModel,
    allowed_models: list[str] | None = None,
    denied_models: list[str] | None = None,
    allowed_metrics: list[str] | None = None,
    denied_dimensions: list[str] | None = None,
) -> ParsedSemanticModel:
    """Return a trimmed copy of the semantic model respecting the allowlist.

    If allowed_models is None, all models are allowed (no restriction).
    denied_models explicitly removes specific models.
    """
    denied_set = set(denied_models or [])
    denied_dim_set = set(denied_dimensions or [])

    filtered_models: list[ModelDef] = []
    for m in model.models:
        if m.name in denied_set:
            continue
        if allowed_models is not None and m.name not in allowed_models:
            continue
        # Filter out denied columns
        if denied_dim_set:
            from dataclasses import replace
            cols = [c for c in m.columns if c.name not in denied_dim_set]
            m = replace(m, columns=cols)
        filtered_models.append(m)

    allowed_model_names = {m.name for m in filtered_models}

    filtered_metrics: list[MetricDef] = []
    for mt in model.metrics:
        if allowed_metrics is not None and mt.name not in allowed_metrics:
            continue
        filtered_metrics.append(mt)

    filtered_rels = [
        r for r in model.relationships
        if r.from_model in allowed_model_names and r.to_model in allowed_model_names
    ]

    return ParsedSemanticModel(
        models=filtered_models,
        metrics=filtered_metrics,
        relationships=filtered_rels,
        hierarchies=model.hierarchies,
    )
