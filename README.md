<div align="center">

# Vela

**对话式商业智能平台 — 自然语言提问，即刻获取数据洞察**

[![CI](https://github.com/MoonQYw/vela/actions/workflows/ci.yml/badge.svg)](https://github.com/MoonQYw/vela/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11+-green.svg)](https://python.org)
[![Node.js](https://img.shields.io/badge/Node.js-18+-green.svg)](https://nodejs.org)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.7+-blue.svg)](https://typescriptlang.org)

[English](#english) | [中文](#产品简介)

</div>

---

## 产品简介

Vela 是一款面向企业的对话式 BI 平台。业务用户通过自然语言提问获取数据洞察，数据工程师通过语义层建模与可视化画布编排 NL2SQL Agent 管线。

融合业界最佳实践：
- **WrenAI** 的语义层驱动理念 — 指标/JOIN/计算字段由引擎确定性展开，而非依赖 LLM 猜测
- **阿里百炼** 的多 Agent 协作与规范文本中间层 — 提升可解释性和可调试性
- **DeerFlow** 的中间件链与执行沙箱 — 纵深安全防御

**双端架构**：

| 端 | 面向用户 | 核心能力 |
|----|---------|---------|
| **Consumer 端** | 业务分析师、运营、管理层 | 对话查询、规范文本确认、图表可视化、收藏导出 |
| **Builder 端** | 数据工程师、AI 工程师 | 语义层建模、Agent 画布编排、Prompt 调优、元数据管理、评测体系 |

## 文档索引

| 文档 | 说明 |
|------|------|
| [PRD - 产品需求文档](docs/PRD.md) | 功能需求、用户角色、权限体系（含语义层 Allowlist）、里程碑规划 |
| [ARCHITECTURE - 架构设计](docs/ARCHITECTURE.md) | 技术栈、系统架构、语义层引擎、规范文本中间层、中间件链、执行沙箱、数据模型、部署方案 |
| [CHANGELOG](CHANGELOG.md) | 版本变更记录 |
| [SECURITY](SECURITY.md) | 安全漏洞报告流程 |

## 技术栈概览

| 层级 | 技术选型 | 状态 |
|------|---------|------|
| 前端 | React 18 + ReactFlow (画布+语义层建模器) + Ant Design + ECharts | ✅ 已实现 |
| 后端 | Python 3.11 + FastAPI + SQLModel | ✅ 已实现 |
| 核心引擎 | 语义层引擎 + 自研 JSON DAG 执行引擎 + LLM Gateway + 执行沙箱 | ✅ 已实现 |
| NL2SQL | 规范文本中间层 + 语义层约束 Schema Linking + 分治 SQL 生成 + 多路投票 | ✅ 已实现 |
| Agent 协作 | Orchestrator + 多子 Agent 并行调度 | ✅ 已实现 |
| 向量检索 | pgvector + BGE-M3 + Cross-Encoder Reranker | ✅ 已实现 |
| 存储 | PostgreSQL 16 + Redis 7 + MinIO | ✅ 已实现 |
| LLM | DeepSeek / Claude / Qwen (多模型路由 + 自动 Failover) | ✅ 已实现 |
| 安全 | 语义层 Allowlist + 10 步中间件链 + SQL 四层纵深防御 + 进程沙箱 | ✅ 已实现 |
| 可观测 | LangFuse + Prometheus /metrics + 结构化日志 | ✅ 已实现 |
| 外部集成 | MCP Server (语义层可被外部 AI Agent 调用) | 🚧 计划中 (V2.0) |
| 前端代码编辑 | Monaco Editor (SQL/JSON 编辑器) | 🚧 计划中 (V1.0) |

## 核心设计理念

| 理念 | 来源 | 说明 |
|------|------|------|
| 语义层驱动 | WrenAI | 指标/JOIN/计算字段用可执行语义模型定义，引擎层确定性展开 |
| 多 Agent 协作 | 阿里百炼 | 复杂任务由 Orchestrator 调度多个专业子 Agent 并行处理 |
| 规范文本中间层 | 阿里百炼 | NL → 结构化意图 → SQL，可解释、可调试、可人工确认 |
| 纵深中间件链 | DeerFlow | 10 步中间件（安全护栏、Token 预算、语义层裁剪等） |
| 画布编排 + JSON IR | 自研 | 前端画布直出 JSON → 后端确定性执行 |
| MCP 协议开放 | WrenAI | 🚧 计划中：语义层作为 MCP Server 供外部 Agent 调用 |

## 功能实现状态

### ✅ 已实现 (MVP)
- 单数据源 NL2SQL 对话 (SSE 流式)
- 语义层引擎 (指标/JOIN/计算字段建模)
- ReactFlow 画布编排 + JSON DAG 执行引擎
- LLM Gateway (多模型路由 + 自动 Failover + Token 计量)
- RBAC + ABAC 权限体系 + 语义层 Allowlist
- pgvector 向量检索 (表/列/SQL 样例) + Cross-Encoder Reranker
- SQL 四层纵深防御 (AST 验证 + 关键字过滤 + SELECT-only + 注入检测)
- 10 步中间件链 (认证/租户隔离/RBAC/输入护栏/限流/PII 扫描/审计)
- Consumer 端：对话 UI、历史、收藏、SQL 查看、图表
- Builder 端：语义层建模器、Agent 画布、Prompt 管理、数据源管理、元数据、SQL 样例、评测、发布
- Admin：用户/角色/策略/审计日志管理
- 深度健康检查 (Postgres + Redis 探针)
- Prometheus /metrics 端点 + 结构化日志

### 🚧 计划中
- Dashboard (V1.5)
- 多数据源支持 (V1.0)
- SSO / OAuth (V1.5)
- MCP Server 协议开放 (V2.0)
- Monaco Editor 集成 (V1.0)
- 灰度发布 + A/B Testing (V2.0)
- Docker 容器沙箱 (V2.0, 当前为进程级沙箱)
- 国际化 i18n

## 里程碑

| 阶段 | 周期 | 交付内容 |
|------|------|---------|
| **MVP** ✅ | 8 周 | 单数据源 NL2SQL 对话 + 基础语义层（指标/JOIN） + 基础画布编排 + 元数据管理 + 基础权限 |
| **V1.0** | +6 周 | 多数据源 + 完整语义层 + 知识库 + SQL 样例 + 规范文本中间层 + 评测体系 + 完整权限 + 发布流程 |
| **V1.5** | +4 周 | Dashboard + 图表推荐 + 多轮对话优化 + 多 Agent 协作 + SSO |
| **V2.0** | +6 周 | 灰度发布 + A/B Testing + 高级画布（并行/循环/子 Agent） + MCP Server + API 开放 |

## Quick Start

### Prerequisites
- Docker & Docker Compose
- Python 3.11+
- Node.js 18+ & pnpm 9+

### 1. Start infrastructure

```bash
docker compose up -d
```

### 2. Start backend

```bash
cd server
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

The server auto-seeds a demo tenant and admin user on first boot.

**Login credentials:** `admin@vela.dev` / `admin123`

### 3. Start frontend

```bash
pnpm install
pnpm dev:consumer   # → http://localhost:3000
pnpm dev:builder    # → http://localhost:3001
```

### 4. Run tests

```bash
# Backend
cd server && pytest -v --cov=app

# Frontend
pnpm test
```

## 项目结构

```
vela/
├── docs/                      # 产品 & 架构文档
│   ├── PRD.md
│   └── ARCHITECTURE.md
│
├── packages/                  # 前端 Monorepo
│   ├── ui/                    # 共享 UI 组件库
│   ├── api-client/            # 共享 API 客户端
│   ├── consumer-app/          # Consumer 端 SPA
│   └── builder-app/           # Builder 端 SPA (含语义层建模器)
│
├── server/                    # 后端服务
│   ├── app/
│   │   ├── api/               # API 路由 (consumer / builder / admin)
│   │   ├── core/
│   │   │   ├── semantic_engine/   # 语义层引擎
│   │   │   ├── dag_engine/        # DAG 执行引擎
│   │   │   ├── llm_gateway/       # LLM Gateway
│   │   │   ├── permission/        # 权限引擎 (含语义层 Allowlist)
│   │   │   ├── sandbox/           # 执行沙箱 (restricted + subprocess)
│   │   │   ├── nl2sql/            # NL2SQL Pipeline (含规范文本)
│   │   │   ├── retrieval/         # 向量检索 + Reranker
│   │   │   └── observability/     # 结构化日志 + Prometheus metrics
│   │   ├── middleware/        # 10 步中间件链
│   │   ├── models/            # 数据模型
│   │   └── services/          # 业务逻辑
│   ├── tests/
│   ├── alembic/               # 数据库迁移
│   └── pyproject.toml
│
├── docker-compose.yml         # 开发环境
├── CHANGELOG.md               # 版本变更记录
├── SECURITY.md                # 安全漏洞报告
└── README.md
```

## Contributing

参见 [CONTRIBUTING.md](CONTRIBUTING.md)。

## License

[Apache License 2.0](LICENSE)

---

<a id="english"></a>

## English

Vela is a conversational Business Intelligence platform for enterprises. Business users ask questions in natural language to get data insights; data engineers model semantic layers and orchestrate NL2SQL Agent pipelines through visual canvases.

### Key Features

- **Semantic Layer Driven** — Metrics, JOINs, and calculated fields are defined in executable semantic models, expanded deterministically by the engine (inspired by [WrenAI](https://github.com/Canner/WrenAI))
- **Multi-Agent Collaboration** — Complex tasks are dispatched to multiple specialized Agents (inspired by Alibaba Bailian)
- **Canonical Text Intermediate Layer** — NL → structured intent → SQL, improving explainability and debuggability
- **Defense-in-Depth Middleware Chain** — 10-step middleware (security guardrails, token budget, PII scanning, sandbox isolation, etc.)
- **Canvas Orchestration + JSON IR** — Frontend canvas produces JSON → backend executes deterministically
- **Cross-Encoder Reranking** — Vector search with optional model-based reranking for better retrieval
- **Deep Health Checks & Prometheus Metrics** — Production-ready observability

### Planned Features
- MCP Protocol — Semantic layer as MCP Server for external AI Agents (V2.0)
- Dashboard & chart recommendation (V1.5)
- Multi-datasource support (V1.0)
- SSO / OAuth integration (V1.5)

### Quick Start

```bash
docker compose up -d          # Start Postgres, Redis, MinIO
cd server && pip install -e ".[dev]"  # Install backend
alembic upgrade head          # Run migrations
pnpm install && pnpm dev      # Start frontend
```

For detailed setup, see the [Chinese section above](#产品简介).
