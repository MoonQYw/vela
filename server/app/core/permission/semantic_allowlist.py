"""Dynamic trimming of semantic model visibility based on user policies."""

from __future__ import annotations

from app.core.semantic_engine.engine import SemanticEngine


def apply_semantic_scope(engine: SemanticEngine, semantic_scope: dict) -> SemanticEngine:
    """Apply semantic_scope from a DataPolicy to trim the engine's visible model."""
    return engine.apply_user_scope(
        allowed_models=semantic_scope.get("allowed_models"),
        denied_models=semantic_scope.get("denied_models"),
        allowed_metrics=semantic_scope.get("allowed_metrics"),
        denied_dimensions=semantic_scope.get("denied_dimensions"),
    )
