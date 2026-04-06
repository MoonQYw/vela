"""Auto-derive JOIN paths using BFS on the relationship graph."""

from __future__ import annotations
from collections import deque

from app.core.semantic_engine.model_parser import ParsedSemanticModel, RelationshipDef


def _build_adjacency(relationships: list[RelationshipDef]) -> dict[str, list[tuple[str, RelationshipDef]]]:
    adj: dict[str, list[tuple[str, RelationshipDef]]] = {}
    for r in relationships:
        adj.setdefault(r.from_model, []).append((r.to_model, r))
        adj.setdefault(r.to_model, []).append((r.from_model, r))
    return adj


def find_join_path(
    model: ParsedSemanticModel,
    source_models: list[str],
) -> list[RelationshipDef]:
    """Given a list of required models, find the minimal set of JOINs connecting them (BFS)."""
    if len(source_models) <= 1:
        return []

    adj = _build_adjacency(model.relationships)
    all_joins: list[RelationshipDef] = []
    connected = {source_models[0]}

    for target in source_models[1:]:
        if target in connected:
            continue
        path = _bfs(adj, connected, target)
        if path:
            for rel in path:
                all_joins.append(rel)
                connected.add(rel.from_model)
                connected.add(rel.to_model)

    return all_joins


def _bfs(
    adj: dict[str, list[tuple[str, RelationshipDef]]],
    sources: set[str],
    target: str,
) -> list[RelationshipDef] | None:
    queue: deque[tuple[str, list[RelationshipDef]]] = deque()
    visited: set[str] = set()

    for s in sources:
        queue.append((s, []))
        visited.add(s)

    while queue:
        current, path = queue.popleft()
        if current == target:
            return path
        for neighbor, rel in adj.get(current, []):
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append((neighbor, path + [rel]))

    return None


def format_join_clause(rel: RelationshipDef) -> str:
    """Format a relationship as a SQL JOIN clause."""
    return (
        f"{rel.join_type} {rel.to_model} ON "
        f"{rel.from_model}.{rel.from_column} = {rel.to_model}.{rel.to_column}"
    )
