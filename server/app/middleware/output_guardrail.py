"""⑨ Output safety guardrail — check LLM output for PII leaks and SQL safety."""

import re

PII_PATTERNS = [
    re.compile(r"\b1[3-9]\d{9}\b"),  # China mobile phone (11 digits starting with 1)
    re.compile(r"\b\d{6}(?:19|20)\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])\d{3}[\dXx]\b"),  # China ID card (18 digits)
    re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),  # email
]


def check_output_safety(text: str) -> tuple[bool, list[str]]:
    """Scan output text for PII leaks. Returns (is_safe, issues)."""
    issues = []
    for pat in PII_PATTERNS:
        if pat.search(text):
            issues.append(f"Potential PII detected (pattern: {pat.pattern[:30]}...)")
    return len(issues) == 0, issues


def check_sql_safety(sql: str) -> tuple[bool, str | None]:
    """Verify generated SQL is SELECT-only (defense-in-depth for AST validator)."""
    stripped = re.sub(r"/\*.*?\*/", " ", sql, flags=re.DOTALL)
    stripped = re.sub(r"--[^\n]*", " ", stripped)
    normalized = " ".join(stripped.split()).upper()

    forbidden = ["DROP ", "ALTER ", "TRUNCATE ", "DELETE ", "INSERT ", "UPDATE ", "CREATE ", "GRANT "]
    for kw in forbidden:
        if kw in normalized:
            return False, f"Forbidden SQL keyword: {kw.strip()}"

    if not normalized.startswith("SELECT") and not normalized.startswith("WITH"):
        return False, "SQL must start with SELECT or WITH"

    clean = normalized.rstrip().rstrip(";")
    if ";" in clean:
        return False, "Multiple SQL statements not allowed"

    return True, None
