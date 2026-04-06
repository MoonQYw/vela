"""Expand metric names to their SQL expressions."""

from __future__ import annotations

from app.core.semantic_engine.model_parser import ParsedSemanticModel


def resolve_metric(model: ParsedSemanticModel, metric_name: str) -> str | None:
    """Look up a metric by name or synonym and return its SQL expression."""
    for m in model.metrics:
        if m.name == metric_name or metric_name in m.synonyms:
            return m.expression
    return None


def resolve_all_metrics(model: ParsedSemanticModel, names: list[str]) -> dict[str, str]:
    """Resolve multiple metric names → {name: sql_expression}."""
    result = {}
    for name in names:
        expr = resolve_metric(model, name)
        if expr:
            result[name] = expr
    return result


def find_metric_by_synonym(model: ParsedSemanticModel, term: str) -> str | None:
    """Find metric matching a user-facing synonym (e.g. '营收' → 'total_revenue')."""
    term_lower = term.lower()
    for m in model.metrics:
        if m.name.lower() == term_lower or m.display_name.lower() == term_lower:
            return m.name
        for syn in m.synonyms:
            if syn.lower() == term_lower:
                return m.name
    return None
