"""Retrieval node — perform vector search."""

from __future__ import annotations

from typing import Any


async def handle_retrieval(config: dict, inputs: dict, context: dict) -> dict[str, Any]:
    query = inputs.get("query", "")
    top_k = config.get("vector_top_k", 20)
    reranker_top_k = config.get("reranker_top_k", 5)
    sources = config.get("sources", [])

    # In production this calls the retrieval engine; for now return placeholder
    return {
        "relevant_tables": [],
        "relevant_columns": [],
        "examples": [],
        "query": query,
        "top_k": top_k,
    }
