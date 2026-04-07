# Security Policy

## Supported Versions

| Version | Supported          |
|---------|--------------------|
| 0.1.x   | :white_check_mark: |

## Reporting a Vulnerability

If you discover a security vulnerability in Vela, please report it responsibly.

**Do NOT open a public GitHub issue for security vulnerabilities.**

Instead, please email: **security@vela.dev** (or open a private advisory via [GitHub Security Advisories](https://github.com/MoonQYw/vela/security/advisories/new))

### What to include

- A description of the vulnerability
- Steps to reproduce the issue
- Potential impact assessment
- Any suggested fixes (optional)

### Response timeline

- **Acknowledgment**: Within 48 hours
- **Initial assessment**: Within 5 business days
- **Fix timeline**: Depends on severity
  - Critical: 7 days
  - High: 14 days
  - Medium: 30 days
  - Low: Next release

## Security Architecture

Vela implements defense-in-depth security:

1. **Input Guardrails** — Prompt injection detection and dangerous SQL pattern filtering
2. **RBAC + ABAC** — Role-based and attribute-based access control
3. **Semantic Layer Allowlist** — Users only see authorized metrics and tables
4. **SQL Validation** — AST-based analysis ensuring SELECT-only queries
5. **Output PII Scanning** — Detect and flag potential PII leaks (phone, ID, email)
6. **Rate Limiting** — Token bucket per-user request throttling
7. **Sandbox Isolation** — Subprocess execution with resource limits for user scripts
8. **JWT Authentication** — Token-based auth with refresh rotation

## Responsible Disclosure

We appreciate the security research community's efforts. Contributors who report valid vulnerabilities will be acknowledged in our release notes (with permission).
