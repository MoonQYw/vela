# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Cross-encoder reranker with model-based reranking and score fallback
- Vector retrieval DAG node connected to actual search engine
- Human review node with Redis-based async approval queue
- Subprocess sandbox for safer untrusted code execution
- PII scanning in output middleware chain
- Deep health check endpoint (`/health`) with Postgres & Redis probing
- Structured JSON logging configuration
- Prometheus metrics endpoint (`/metrics`)
- `SECURITY.md`, `CODE_OF_CONDUCT.md`, `CHANGELOG.md`
- GitHub Dependabot configuration
- Pre-commit hooks configuration (ruff, eslint)
- Production environment configuration guide (`.env.production.example`)
- `pytest-cov` for test coverage reporting
- Frontend test execution in CI pipeline

### Changed
- Dockerfile refactored to multi-stage build with non-root user
- CI workflow updated with coverage reporting and Alembic migration check
- README updated to accurately distinguish implemented vs planned features

### Fixed
- Missing `pnpm-lock.yaml` that caused CI `--frozen-lockfile` failures

## [0.1.0] - 2026-04-05

### Added
- Initial project scaffold with monorepo structure
- Consumer app: chat UI with SSE streaming, history, favorites
- Builder app: semantic layer modeler (ReactFlow), agent canvas, CRUD pages
- Backend: FastAPI with async PostgreSQL, Redis, MinIO
- NL2SQL pipeline with canonical text intermediate layer
- Semantic layer engine with model parser and resolvers
- DAG execution engine with JSON IR
- LLM gateway with multi-model routing and failover
- RBAC + ABAC permission system with semantic layer allowlist
- SQL validation (sqlglot-based AST analysis)
- 10-step middleware chain (auth, guardrails, rate limiting, audit)
- pgvector-based hybrid search (tables, columns, SQL examples)
- Alembic database migrations
- Docker Compose development environment
- GitHub Actions CI (backend tests, frontend lint, Docker build)
- Product Requirements Document (PRD) and Architecture Design docs
