"""Schema pre-filter — hide unauthorized tables/columns from LLM context."""

from __future__ import annotations


def filter_schema_context(
    tables: list[dict],
    allowed_tables: set[str] | None = None,
    denied_columns: set[str] | None = None,
) -> list[dict]:
    """Filter table/column metadata before it reaches the LLM prompt."""
    denied_cols = denied_columns or set()

    result = []
    for t in tables:
        if allowed_tables is not None and t.get("table_name") not in allowed_tables:
            continue
        filtered = {**t}
        if "columns" in filtered:
            filtered["columns"] = [
                c for c in filtered["columns"]
                if c.get("column_name") not in denied_cols
            ]
        result.append(filtered)
    return result
