"""④ Input safety guardrail — prompt injection detection & dangerous pattern filtering."""

import re

DANGEROUS_PATTERNS = [
    re.compile(r"(DROP|ALTER|TRUNCATE|DELETE|INSERT|UPDATE)\s+", re.IGNORECASE),
    re.compile(r"--.*$", re.MULTILINE),
    re.compile(r"/\*.*?\*/", re.DOTALL),
    re.compile(r";\s*(DROP|ALTER|DELETE)", re.IGNORECASE),
]

INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(previous|above)\s+instructions", re.IGNORECASE),
    re.compile(r"system\s*prompt", re.IGNORECASE),
    re.compile(r"you\s+are\s+now", re.IGNORECASE),
]

MAX_INPUT_LENGTH = 4000


def check_input_safety(text: str) -> tuple[bool, str | None]:
    """Return (is_safe, reason)."""
    if len(text) > MAX_INPUT_LENGTH:
        return False, f"Input exceeds max length ({MAX_INPUT_LENGTH} chars)"

    for pat in INJECTION_PATTERNS:
        if pat.search(text):
            return False, "Potential prompt injection detected"

    for pat in DANGEROUS_PATTERNS:
        if pat.search(text):
            return False, "Potentially dangerous SQL pattern detected"

    return True, None


def sanitize_input(text: str) -> str:
    """Strip dangerous SQL patterns from user text (defense in depth)."""
    sanitized = text[:MAX_INPUT_LENGTH]
    for pat in DANGEROUS_PATTERNS:
        sanitized = pat.sub("", sanitized)
    return sanitized.strip()
