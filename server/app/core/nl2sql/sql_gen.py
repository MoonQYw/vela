"""⑤ SQL generation — semantic layer expansion + self-repair."""

from __future__ import annotations

import json

from app.core.llm_gateway.gateway import llm_complete

SQL_GEN_SYSTEM_PROMPT = """You are an expert SQL generator for a Business Intelligence platform.

Given:
- User query and its canonical (structured) representation
- Semantic model context (tables, columns, metrics, JOINs)
- Metric SQL expressions already resolved by the semantic engine
- Few-shot SQL examples

Generate a valid PostgreSQL SELECT query.

Rules:
1. Use ONLY the tables and columns from the provided schema context
2. Use the metric expressions exactly as provided (do not guess aggregation functions)
3. Apply JOIN clauses exactly as provided
4. Handle time filters correctly (use date functions for relative time like "上个月")
5. Always include GROUP BY for aggregated queries
6. Do NOT use DDL/DML/DELETE/UPDATE — only SELECT

Respond with ONLY the SQL query, no explanation."""


SQL_REPAIR_SYSTEM_PROMPT = """You are an expert SQL debugger. The previous SQL query failed validation or execution.

Given:
- The original user query
- The failed SQL
- The error message
- The database schema context

Fix the SQL to resolve the error while preserving the original query intent.

Rules:
1. Only generate SELECT statements
2. Use only tables and columns from the provided schema
3. Fix the specific error mentioned
4. Respond with ONLY the corrected SQL, no explanation"""


def _strip_code_fences(text: str) -> str:
    """Remove markdown code fences from LLM output."""
    text = text.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        text = "\n".join(lines[1:-1] if lines[-1].startswith("```") else lines[1:])
    return text.strip()


async def generate_sql(
    query: str,
    canonical_text: dict,
    schema_context: str,
    metric_expressions: dict[str, str],
    join_clauses: list[str],
    sql_examples: list[dict],
) -> str:
    examples_text = ""
    for ex in sql_examples[:3]:
        examples_text += f"\nQ: {ex.get('question', '')}\nSQL: {ex.get('sql', '')}\n"

    metrics_text = "\n".join(f"  {name} = {expr}" for name, expr in metric_expressions.items())
    joins_text = "\n".join(f"  {j}" for j in join_clauses) if join_clauses else "  (none)"

    prompt = f"""User Query: {query}

Canonical Intent:
{json.dumps(canonical_text, ensure_ascii=False, indent=2)}

Schema Context:
{schema_context}

Pre-resolved Metric Expressions:
{metrics_text}

Pre-resolved JOIN Clauses:
{joins_text}

Few-shot Examples:
{examples_text}

Generate the SQL:"""

    result = await llm_complete(
        messages=[
            {"role": "system", "content": SQL_GEN_SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        temperature=0,
        max_tokens=2000,
    )

    return _strip_code_fences(result.get("content") or "")


async def repair_sql(
    original_sql: str,
    error_message: str,
    query: str,
    schema_context: str,
) -> str:
    """Attempt to fix a failed SQL query by feeding the error back to the LLM."""
    prompt = f"""Original user query: {query}

Failed SQL:
{original_sql}

Error: {error_message}

Schema Context:
{schema_context}

Generate the corrected SQL:"""

    result = await llm_complete(
        messages=[
            {"role": "system", "content": SQL_REPAIR_SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        temperature=0,
        max_tokens=2000,
    )

    return _strip_code_fences(result.get("content") or original_sql)
