"""Semantic Layer Engine — main entry point."""

from __future__ import annotations

from app.core.semantic_engine.model_parser import ParsedSemanticModel, parse_semantic_model
from app.core.semantic_engine.metric_resolver import resolve_all_metrics, find_metric_by_synonym
from app.core.semantic_engine.join_resolver import find_join_path, format_join_clause
from app.core.semantic_engine.allowlist import apply_allowlist


class SemanticEngine:
    """Stateless engine that operates on a parsed semantic model."""

    def __init__(self, model_json: dict):
        self._raw = model_json
        self._model = parse_semantic_model(model_json)

    @property
    def model(self) -> ParsedSemanticModel:
        return self._model

    def apply_user_scope(
        self,
        allowed_models: list[str] | None = None,
        denied_models: list[str] | None = None,
        allowed_metrics: list[str] | None = None,
        denied_dimensions: list[str] | None = None,
    ) -> "SemanticEngine":
        """Return a new engine instance with restricted scope."""
        trimmed = apply_allowlist(
            self._model,
            allowed_models=allowed_models,
            denied_models=denied_models,
            allowed_metrics=allowed_metrics,
            denied_dimensions=denied_dimensions,
        )
        engine = SemanticEngine.__new__(SemanticEngine)
        engine._raw = self._raw
        engine._model = trimmed
        return engine

    def resolve_metrics(self, metric_names: list[str]) -> dict[str, str]:
        """Resolve metric names/synonyms → SQL expressions."""
        resolved_names = []
        for name in metric_names:
            found = find_metric_by_synonym(self._model, name)
            if found:
                resolved_names.append(found)
            else:
                resolved_names.append(name)
        return resolve_all_metrics(self._model, resolved_names)

    def resolve_joins(self, required_models: list[str]) -> list[str]:
        """Given required models, return the JOIN clauses needed."""
        join_rels = find_join_path(self._model, required_models)
        return [format_join_clause(r) for r in join_rels]

    def get_model_names(self) -> list[str]:
        return [m.name for m in self._model.models]

    def get_model_summary(self) -> str:
        """Generate a concise summary for LLM context."""
        lines = []
        for m in self._model.models:
            cols = ", ".join(f"{c.name}({c.type})" for c in m.columns)
            lines.append(f"Table: {m.name} [{m.description}] — columns: {cols}")
            for cf in m.calculated_fields:
                lines.append(f"  Calculated: {cf.name} = {cf.expression}")

        for mt in self._model.metrics:
            lines.append(f"Metric: {mt.display_name} ({mt.name}) = {mt.expression}")
            if mt.synonyms:
                lines.append(f"  Synonyms: {', '.join(mt.synonyms)}")

        for r in self._model.relationships:
            lines.append(f"Relation: {r.from_model}.{r.from_column} → {r.to_model}.{r.to_column} ({r.join_type})")

        return "\n".join(lines)
