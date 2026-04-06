"""⑥ SQL validation — sqlglot AST parsing + safety checks."""

from __future__ import annotations

import sqlglot
from sqlglot import exp

FORBIDDEN_STATEMENT_TYPES = (
    exp.Drop, exp.Create, exp.Insert, exp.Update, exp.Delete,
    exp.Alter, exp.Grant,
)

FORBIDDEN_FUNCTIONS = frozenset({
    "PG_SLEEP", "DBLINK", "LO_IMPORT", "LO_EXPORT",
    "PG_READ_FILE", "PG_READ_BINARY_FILE", "PG_LS_DIR",
    "PG_STAT_FILE", "COPY", "PG_TERMINATE_BACKEND",
})


def validate_sql(sql: str, dialect: str = "postgres") -> tuple[bool, str | None]:
    """Validate that SQL is a safe SELECT statement.

    Returns (is_valid, error_message).
    """
    try:
        statements = sqlglot.parse(sql, dialect=dialect)
    except Exception as e:
        return False, f"SQL parse error: {e}"

    if len(statements) != 1:
        return False, f"Expected 1 statement, got {len(statements)}"

    stmt = statements[0]

    for forbidden in FORBIDDEN_STATEMENT_TYPES:
        if isinstance(stmt, forbidden):
            return False, f"Forbidden statement type: {type(stmt).__name__}"

    if isinstance(stmt, exp.With):
        body = stmt.this
        if not isinstance(body, (exp.Select, exp.Union)):
            return False, f"CTE body must be SELECT, got {type(body).__name__}"
    elif not isinstance(stmt, (exp.Select, exp.Union)):
        return False, f"Only SELECT statements allowed, got {type(stmt).__name__}"

    for func in stmt.find_all(exp.Anonymous):
        name = func.name.upper()
        if name in FORBIDDEN_FUNCTIONS:
            return False, f"Forbidden function: {name}"

    for func in stmt.find_all(exp.Func):
        name = type(func).__name__.upper()
        if name in FORBIDDEN_FUNCTIONS:
            return False, f"Forbidden function: {name}"
        sql_name = getattr(func, "sql_name", lambda: "")()
        if sql_name and sql_name.upper() in FORBIDDEN_FUNCTIONS:
            return False, f"Forbidden function: {sql_name}"

    return True, None


def format_sql(sql: str, dialect: str = "postgres") -> str:
    """Pretty-print SQL."""
    try:
        return sqlglot.transpile(sql, read=dialect, write=dialect, pretty=True)[0]
    except Exception:
        return sql
