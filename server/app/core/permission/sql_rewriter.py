"""SQL rewriter — inject row filters and column masks into SQL AST using sqlglot."""

from __future__ import annotations

import sqlglot
from sqlglot import exp


def inject_row_filters(sql: str, row_filters: dict[str, list[str]], dialect: str = "postgres") -> str:
    """Inject WHERE conditions from data policy into the outermost SELECT."""
    if not row_filters:
        return sql

    try:
        tree = sqlglot.parse_one(sql, dialect=dialect)
    except Exception:
        return sql

    select_node = tree.find(exp.Select) if not isinstance(tree, exp.Select) else tree

    for table_name, conditions in row_filters.items():
        for table_ref in (select_node or tree).find_all(exp.Table):
            ref_name = table_ref.alias or table_ref.name
            if ref_name == table_name or table_ref.name == table_name:
                for cond_str in conditions:
                    cond_expr = sqlglot.parse_one(cond_str, into=exp.Condition, dialect=dialect)
                    tree = tree.where(cond_expr)
                break

    return tree.sql(dialect=dialect)


def apply_column_masks(sql: str, column_masks: dict[str, dict], dialect: str = "postgres") -> str:
    """Replace masked columns with their mask expressions."""
    if not column_masks:
        return sql

    try:
        tree = sqlglot.parse_one(sql, dialect=dialect)
    except Exception:
        return sql

    replacements: list[tuple[exp.Column, exp.Expression]] = []
    for col_ref in tree.find_all(exp.Column):
        full_name = f"{col_ref.table}.{col_ref.name}" if col_ref.table else col_ref.name
        if full_name in column_masks:
            mask_config = column_masks[full_name]
            method = mask_config.get("method", "redact")
            if method == "phone_mask":
                mask_expr = f"CONCAT(LEFT({full_name}, 3), '****', RIGHT({full_name}, 4))"
            elif method == "email_mask":
                mask_expr = f"CONCAT(LEFT({full_name}, 2), '***@', SPLIT_PART({full_name}, '@', 2))"
            else:
                mask_expr = "'[REDACTED]'"
            replacement = sqlglot.parse_one(mask_expr, dialect=dialect)
            replacements.append((col_ref, replacement))

    for col_ref, replacement in replacements:
        col_ref.replace(replacement)

    return tree.sql(dialect=dialect)
