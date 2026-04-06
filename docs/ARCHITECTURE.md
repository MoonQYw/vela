# ChatBI 系统架构设计

> 版本：v0.4 | 更新日期：2026-04-05
>
> v0.4 变更：实现竞品对标改进 — 多轮对话、SQL 自修复、RBAC 鉴权、数据源脱敏、DAG 并行执行、Checkpoint、LangFuse 追踪、图表推荐、推荐问题、反馈闭环

---

## 1. 架构总览

```
┌────────────────────────────────────────────────────────────────────┐
│                           客户端层                                  │
│                                                                    │
│   Consumer 端 (Next.js + Ant Design)    Builder 端 (Next.js + Ant Design + ReactFlow)
│   ─────────────────────────────────    ──────────────────────────────────────────────
│   • 对话界面 (SSE 流式)                 • 语义层建模器 (ReactFlow 画布)
│   • 规范文本展示                        • Agent 编排画布 (ReactFlow)
│   • SQL 查看 (折叠)                     • Prompt 管理
│   • 数据表格                           • 数据源管理 (接入/测试/同步)
│   • 历史/收藏 (UI 骨架)                 • 元数据管理 (表/字段描述)
│                                        • SQL 样例管理 (CRUD + 召回测试)
│                                        • 用户/角色管理
│                                        • 评测/发布 (UI 骨架)
└─────────────────────────┬──────────────────────────────────────────┘
                          │ REST / SSE
                          ▼
┌────────────────────────────────────────────────────────────────────┐
│                      中间件链 (ChatBIMiddlewareChain)                │
│                                                                    │
│   ① JWT 认证 (FastAPI Depends)     ④ 输入护栏 (input_guardrail.py)  │
│   ② 租户隔离 (FastAPI Depends)     ⑦ 请求限流 (rate_limit.py)      │
│   ③ RBAC (require_permission)               ⑨ 输出护栏 (output_guardrail.py) │
│   Request-ID + 耗时日志                                            │
└─────────────────────────┬──────────────────────────────────────────┘
                          │
                          ▼
┌────────────────────────────────────────────────────────────────────┐
│                      API 服务层 (FastAPI Async)                     │
│                                                                    │
│   /api/auth/*          认证路由 (login, register, refresh)          │
│   /api/consumer/*      对话 API (chat SSE, history, favorites)      │
│   /api/builder/*       建模 API (agents, prompts, datasources,      │
│                        semantic-layer, sql-examples, publish, etc.)  │
│   /api/admin/*         管理 API (users, roles, policies, audit)     │
└─────────────────────────┬──────────────────────────────────────────┘
                          │
                          ▼
┌────────────────────────────────────────────────────────────────────┐
│                        核心引擎层                                    │
│                                                                    │
│  ┌─────────────────┐ ┌──────────────┐ ┌─────────────────────────┐ │
│  │ NL2SQL Pipeline │ │ DAG 执行引擎  │ │ 语义层引擎               │ │
│  │ ───────────────  │ │ ────────────  │ │ ──────────              │ │
│  │ ① 意图识别(LLM) │ │ IR 解析      │ │ 模型解析 (model_parser)  │ │
│  │ ② Query Rewrite │ │ 拓扑排序     │ │ 指标展开 (metric_resolver)│ │
│  │ ③ 规范文本生成   │ │ 条件分支     │ │ JOIN 推导 (join_resolver)│ │
│  │ ④ Schema Linking│ │  (_safe_eval) │ │ Allowlist (allowlist)   │ │
│  │ ⑤ SQL 生成      │ │ 流式事件输出  │ │ 用户作用域裁剪           │ │
│  │ ⑥ SQL 校验(AST) │ │ Cycle 检测   │ └─────────────────────────┘ │
│  │ ⑦ 权限改写      │ │ 错误捕获     │                             │
│  │ ⑧ SQL 执行      │ └──────────────┘ ┌─────────────────────────┐ │
│  │ ⑨ 结果摘要      │                   │ 权限引擎                 │ │
│  └─────────────────┘                   │ ──────────              │ │
│                                        │ RBAC (rbac.py)          │ │
│  ┌─────────────────┐                   │ ABAC (abac.py) - 带转义 │ │
│  │ LLM Gateway     │                   │ 语义层 Allowlist        │ │
│  │ ───────────────  │                   │ SQL 改写 (sqlglot AST)  │ │
│  │ LiteLLM 统一接口 │                   │ Schema 过滤             │ │
│  │ 自动 Failover   │                   └─────────────────────────┘ │
│  │ 指数退避重试     │                                               │
│  │ 实际模型计量     │                                               │
│  └─────────────────┘                                               │
│                                                                    │
│  ┌───────────────────────┐  ┌──────────────────────────────────┐   │
│  │ 向量检索              │  │ 执行沙箱 (script 节点)           │   │
│  │ ─────────             │  │ ──────────                      │   │
│  │ Embedder (BGE-M3)     │  │ 受限 builtins (无 type/import)  │   │
│  │ Indexer (pgvector)    │  │ 白名单函数 + json 模块           │   │
│  │ Searcher (ANN + 重排) │  │ result 类型验证                  │   │
│  │ Reranker (score 排序) │  └──────────────────────────────────┘   │
│  └───────────────────────┘                                         │
└─────────────────────────┬──────────────────────────────────────────┘
                          │
                          ▼
┌────────────────────────────────────────────────────────────────────┐
│                          存储层                                     │
│                                                                    │
│  PostgreSQL 16 + pgvector         Redis              MinIO / S3    │
│  ──────────────────────           ─────              ─────────     │
│  • 25 张业务表                    • 会话上下文        • 知识库文档   │
│  • 语义模型 JSON                  • 查询缓存 (规划)   • 导出文件    │
│  • 向量索引 (VECTOR 1024)         • 限流计数 (规划)                 │
│  • Agent workflow JSON                                             │
│  • Prompt 版本                                                     │
│  • 审计日志                                                        │
└─────────────────────────┬──────────────────────────────────────────┘
                          │
                          ▼
┌────────────────────────────────────────────────────────────────────┐
│                       目标数据源 (用户业务库)                        │
│                                                                    │
│  PostgreSQL (MVP)    MySQL (规划)    ClickHouse (规划)              │
└────────────────────────────────────────────────────────────────────┘
```

---

## 2. 技术栈选型（MVP 实际使用）

### 2.1 前端

| 模块 | 技术选型 | 说明 |
|------|---------|------|
| 项目管理 | **Turborepo + pnpm workspace** | Monorepo |
| 框架 | **Next.js (App Router)** | 两端均使用 |
| UI 组件库 | **Ant Design 5** + `antd/locale/zh_CN` | 中文国际化 |
| 画布编排 | **@xyflow/react (ReactFlow)** | 语义层 + Agent 编排 |
| 图表可视化 | **echarts-for-react** + **echarts** | ChartRenderer 组件 |
| 状态管理 | **Zustand** (persist middleware) | auth store / chat store |
| 请求层 | **@tanstack/react-query v5** | 缓存 + 自动刷新 |
| API 客户端 | **自研 @chatbi/api-client** | fetch 封装 + SSE + 类型定义 + React Query hooks |

前端 Monorepo 实际结构：

```
packages/
├── ui/                  # 共享组件库 (ChatMessage, DataTable, SQLViewer,
│                        #   CanonicalTextEditor, ChartRenderer, AppLayout)
├── api-client/          # 共享 API 层 (client.ts, sse.ts, types.ts, hooks.ts)
│                        #   统一 auth token 管理 (getAuthHeaders)
├── consumer-app/        # Consumer 端 Next.js App
│   ├── (main)/chat/     #   对话页面 (SSE + AbortController 清理)
│   ├── (main)/history/  #   历史页面 (骨架)
│   ├── (main)/favorites/#   收藏页面 (骨架)
│   └── store/           #   auth.ts + chat.ts (Zustand)
└── builder-app/         # Builder 端 Next.js App
    ├── (main)/datasources/    # 数据源管理 (CRUD + 测试连接 + Schema 同步)
    ├── (main)/metadata/       # 元数据管理 (表/字段描述)
    ├── (main)/semantic-layer/ # 语义层编辑器 (ReactFlow 画布)
    ├── (main)/agents/         # Agent 编排 (ReactFlow 画布)
    ├── (main)/prompts/        # Prompt 管理 (编辑 + 版本)
    ├── (main)/sql-examples/   # SQL 样例管理
    ├── (main)/evaluation/     # 评测管理 (骨架)
    ├── (main)/users/          # 用户管理
    ├── (main)/roles/          # 角色管理
    └── (main)/policies/       # 数据策略管理
```

### 2.2 后端

| 模块 | 技术选型 | 说明 |
|------|---------|------|
| 语言 | **Python 3.11+** | |
| Web 框架 | **FastAPI** + **Starlette BaseHTTPMiddleware** | |
| ORM | **SQLModel** + **SQLAlchemy 2.0 async** | |
| 数据库驱动 | **asyncpg** | PostgreSQL async 驱动 |
| 数据库迁移 | **Alembic** | |
| LLM 调用 | **LiteLLM** | 统一 OpenAI/Claude/DeepSeek/Qwen 接口 |
| SQL 解析 | **sqlglot** | AST 解析、安全校验、SQL 改写 |
| JWT | **python-jose** | |
| 密码 | **passlib[bcrypt]** (bcrypt <5.0) | |
| 模板引擎 | **Jinja2** | Prompt 模板渲染 |
| 向量 | **pgvector** | PostgreSQL 向量扩展 |
| Token 计数 | **tiktoken** | |
| 日志 | **loguru** | |
| LLM 可观测 | **LangFuse** (可选) | 全链路 LLM 调用追踪 |
| 配置 | **pydantic-settings** | 环境变量 + .env 文件 |
| HTTP 客户端 | **httpx** | |

### 2.3 NL2SQL 核心（MVP 实际实现）

| 模块 | 技术 | 说明 |
|------|------|------|
| 意图识别 | **LLM (DeepSeek)** | MVP 用 LLM，后续可切换微调 BERT |
| Query Rewrite | **LLM** | 多轮指代消解 |
| 规范文本生成 | **LLM + 语义层约束** | 输出结构化 JSON |
| Schema Linking | **3 级召回** (精确匹配 + 向量 + SQL 样例) + **score 排序** | |
| SQL 生成 | **LLM + 语义层展开** | 指标/JOIN 由引擎确定性提供 |
| SQL 校验 | **sqlglot AST** (白名单 SELECT, 禁止 DDL/DML/危险函数) | |
| SQL 安全 | **字符串级检查** (去注释后匹配禁止关键词) | 与 AST 校验双层防御 |
| 权限改写 | **sqlglot AST** (行过滤注入 + 列脱敏替换) | |
| 默认模型 | **deepseek/deepseek-chat** | 通过 LiteLLM 统一调用 |

### 2.4 基础设施

| 模块 | 技术选型 |
|------|---------|
| 容器化 | **Docker** + **Docker Compose** |
| 测试 | **pytest** + **pytest-asyncio** (后端 134 tests) / **vitest** (前端) |
| 包管理 | **pnpm** (前端) / **hatch + pip** (后端) |

---

## 3. 核心引擎详细设计

### 3.1 语义层引擎

语义层将元数据从"纯文本描述"升级为"可执行语义模型"。

#### 语义模型 JSON 格式（实际使用）

```json
{
  "models": [
    {
      "name": "orders",
      "description": "订单主表",
      "table_name": "orders",
      "columns": [
        { "name": "id", "type": "integer", "description": "订单ID" },
        { "name": "amount", "type": "decimal", "description": "订单金额" },
        { "name": "region", "type": "string", "description": "区域" }
      ],
      "calculated_fields": [
        { "name": "order_year", "expression": "EXTRACT(YEAR FROM created_at)", "type": "integer" }
      ]
    }
  ],
  "metrics": [
    {
      "name": "total_revenue",
      "display_name": "总营收",
      "expression": "SUM(orders.amount)",
      "model": "orders",
      "synonyms": ["营收", "总收入", "revenue"]
    }
  ],
  "relationships": [
    {
      "from": { "model": "orders", "column": "customer_id" },
      "to": { "model": "customers", "column": "id" },
      "join_type": "LEFT JOIN"
    }
  ]
}
```

#### 引擎核心类：`SemanticEngine`

```
SemanticEngine(model_json)
├── model: ParsedSemanticModel       # 解析后的结构化模型
├── resolve_metrics(names) → dict    # 指标名/同义词 → SQL 表达式
├── resolve_joins(models) → list     # 模型列表 → JOIN 子句
├── get_model_summary() → str        # 生成 LLM 上下文摘要
├── get_model_names() → list         # 可见模型列表
└── apply_user_scope(allowed/denied) → SemanticEngine  # 返回裁剪后的新引擎
```

#### 子模块

| 文件 | 职责 |
|------|------|
| `model_parser.py` | JSON → ParsedSemanticModel (models + metrics + relationships) |
| `metric_resolver.py` | 指标名 → SQL 表达式，支持同义词查找 |
| `join_resolver.py` | 模型依赖图 → JOIN 子句列表 |
| `allowlist.py` | 按 allowed/denied 列表裁剪模型对象 |
| `engine.py` | 组合以上模块的入口类 |

---

### 3.2 NL2SQL Pipeline

Pipeline 实现为异步生成器函数 `run_nl2sql_pipeline()`，每个步骤通过 `yield` 产出 SSE 事件：

```
用户问题
  │
  ▼
① classify_intent(query) ──→ { intent, confidence }
  │ 如果 chitchat → 直接返回闲聊回复
  ▼
② rewrite_query(query, history) ──→ 自包含查询
  │ 多轮对话时消解指代
  ▼
③ generate_canonical_text(query, model_summary) ──→ 结构化意图 JSON
  │ yield event: canonical_text
  ▼
④ schema_linking(query, engine, session, tenant_id)
  │ 三级召回: 语义层精确匹配 → 向量召回 → SQL 样例
  │ score 排序
  ▼
  engine.resolve_metrics(canonical.metrics) ──→ 指标 SQL 表达式
  engine.resolve_joins(required_models)     ──→ JOIN 子句
  │
  ▼
⑤ generate_sql(query, canonical, schema_context, metrics, joins, examples)
  │ yield event: sql
  ▼
⑥ validate_sql(sql) ──→ sqlglot AST 白名单校验
  │ check_sql_safety(sql) ──→ 字符串级二次检查
  ▼
⑦ inject_row_filters(sql, row_filters) ──→ 行级过滤
  │ apply_column_masks(sql, column_masks) ──→ 列级脱敏
  ▼
⑧ handle_sql_exec(config, inputs, context)
  │ yield event: query_result
  ▼
⑨ summarize_result(query, columns, rows, count) ──→ 自然语言摘要
  │ yield event: summary
  ▼
  yield event: done
```

所有 LLM 调用模块均对 `None` 返回值做了防御处理：`result.get("content") or ""`。

**SQL 自修复循环**：当 SQL 校验失败或执行报错时，pipeline 会将原始 SQL + 错误信息反馈给 LLM 重新生成（`repair_sql()`），最多重试 2 次。校验和执行两个阶段都有独立的修复循环。

**图表推荐**：pipeline 执行完成后，`_recommend_chart()` 基于查询结果的列类型和行数自动推荐图表类型（pie/bar/line），通过 `chart_config` 事件发送给前端。

**规范文本用户编辑**：前端 `CanonicalTextEditor` 支持编辑模式，用户修改后提交 `canonical_text` 参数，pipeline 跳过 intent/rewrite/canonical 步骤直接进入 schema linking。

---

### 3.3 DAG 执行引擎

#### 核心组件

| 文件 | 职责 |
|------|------|
| `ir.py` | 定义 WorkflowIR / NodeDef / EdgeDef 数据结构，解析 JSON |
| `executor.py` | DAGExecutor 类：拓扑排序 + 节点调度 + 条件分支 |
| `checkpoint.py` | 状态持久化（规划中） |

#### DAGExecutor 执行流程

```
1. 解析 WorkflowIR → 构建节点映射表 + 入度图 + 邻接表
2. 拓扑分层（_topo_layers）：将节点按依赖关系分为多层
   └── 检测环：总节点数 != 分层总数 → 抛出 ValueError
3. 逐层执行：
   a. 单节点层 → 串行执行
   b. 多节点层 → asyncio.gather 并行执行
   c. 每个节点执行前：
      - 检查 incoming edge 条件（_safe_eval）
      - 尝试从 Checkpoint 加载已有结果（跳过执行）
      - 查找节点类型对应的 handler
      - 解析输入变量引用（$node_id.key / $global.key）
      - 调用 handler(config, inputs, context)
      - 存储结果 + 写入 Checkpoint
      - 异常 → 记录 error 继续执行
4. 返回所有节点结果
```

#### 安全表达式求值 `_safe_eval()`

替代 `eval()` 的安全方案，基于 Python `ast` 模块：

| 支持 | 不支持（阻止） |
|------|-------------|
| 比较: `==`, `!=`, `>`, `<`, `>=`, `<=` | 函数调用: `len()`, `__import__()` |
| 布尔: `and`, `or`, `not` | 属性访问: `x.__class__` |
| 常量: 数字、字符串 | 索引/切片: `x[0]` |
| 变量引用 | 赋值、lambda、推导式 |
| `in` / `not in` | 任何其他 AST 节点类型 |
| 链式比较: `1 < x < 10` | |

#### 支持的节点类型（MVP）

| 节点类型 | 处理器 | 说明 |
|---------|--------|------|
| `llm_call` | `handle_llm_call` | Jinja2 模板渲染 + LLM 调用 |
| `retrieval` | `handle_retrieval` | 向量检索 |
| `semantic_query` | `handle_semantic_query` | 语义层查询 |
| `sql_exec` | `handle_sql_exec` | SQL 执行（try/finally 确保 engine.dispose） |
| `condition` | `handle_condition` | 条件分支（_safe_eval） |
| `script` | `handle_script` | 受限沙箱执行 |
| `human_review` | `handle_human_review` | 人工审核节点 |

#### 流式执行 `execute_streaming()`

与 `execute()` 相同的逻辑（含 edge condition 检查），但通过 `yield` 产出事件：
- `node_start` / `node_complete` / `node_error` / `node_skip`

---

### 3.4 LLM Gateway

```
llm_complete() ──→ with_failover(model, call_fn) ──→ litellm.acompletion()
    │                    │
    │                    ├── 主模型失败 → 尝试 fallback 列表
    │                    ├── 每个模型最多重试 3 次
    │                    └── 指数退避: 1s → 2s → 4s
    │
    ├── 记录实际使用的模型（failover 后可能不是原始模型）
    ├── record_llm_call() → loguru 日志
    ├── record_generation() → LangFuse trace（如果启用）
    └── 返回 { content, model, usage }

llm_stream() ──→ litellm.acompletion(stream=True)
    └── 逐 chunk yield content（无 failover，规划中）
```

Failover 映射：
```
deepseek/deepseek-chat → [openai/gpt-4o-mini, anthropic/claude-sonnet-4-20250514]
openai/gpt-4o          → [anthropic/claude-sonnet-4-20250514, deepseek/deepseek-chat]
anthropic/claude-sonnet-4-20250514 → [openai/gpt-4o, deepseek/deepseek-chat]
```

---

### 3.5 权限引擎

#### ABAC 策略评估 (`abac.py`)

用户属性插值到行过滤条件中，**使用 SQL 转义防注入**：
- 字符串值：`${region}` → `'east'`（单引号包裹，内部 `'` → `''`）
- 列表值：`${departments}` → `'d1', 'd2', 'd3'`

#### SQL 改写 (`sql_rewriter.py`)

使用 sqlglot AST 操作：
- `inject_row_filters()`：向外层 SELECT 的 WHERE 子句追加条件
- `apply_column_masks()`：**先收集替换列表，再统一应用**（避免迭代中修改 AST）

支持的脱敏方法：
| method | 效果 |
|--------|------|
| `phone_mask` | `CONCAT(LEFT(col, 3), '****', RIGHT(col, 4))` |
| `email_mask` | `CONCAT(LEFT(col, 2), '***@', SPLIT_PART(col, '@', 2))` |
| `redact` | `'[REDACTED]'` |

---

### 3.6 SQL 安全校验 (`sql_validate.py`)

双层防御：

**Layer 1 — AST 校验：**
- 只允许 1 条语句
- 禁止类型：`Drop`, `Create`, `Insert`, `Update`, `Delete`, `Alter`, `Grant`
- CTE (`WITH`) 允许，但验证 body 必须是 `SELECT` / `UNION`
- 禁止函数（Anonymous + Func 两类扫描）：`PG_SLEEP`, `DBLINK`, `LO_IMPORT`, `LO_EXPORT`, `PG_READ_FILE`, `PG_READ_BINARY_FILE`, `PG_LS_DIR`, `PG_STAT_FILE`, `COPY`, `PG_TERMINATE_BACKEND`

**Layer 2 — 字符串检查 (`output_guardrail.check_sql_safety`)：**
- 去除 SQL 注释（`/* */` 和 `--`）后检查
- 禁止关键词：`DROP`, `ALTER`, `TRUNCATE`, `DELETE`, `INSERT`, `UPDATE`, `CREATE`, `GRANT`
- 必须以 `SELECT` 或 `WITH` 开头
- 去除尾部 `;` 后不允许包含 `;`（阻止堆叠查询）

---

## 4. 前端架构

### 4.1 认证流程

```
login → POST /api/auth/login → { access_token, refresh_token }
  ├── setAuthToken(access_token)  → client.ts 内存 token
  ├── Zustand persist → localStorage
  └── SSE 请求通过 getAuthHeaders() 共享同一 token
```

> refresh_token 自动刷新已在 `api-client` 中实现（401 时自动尝试刷新）。路由级鉴权守卫已在两端 Layout 中实现。

### 4.2 SSE 聊天流程

```
handleSend() →
  abortRef.current?.abort()                    // 取消上一个请求
  abortRef.current = sseClient("/api/consumer/chat", body, {
    onMessage(event, data) →                    // 解析 SSE 事件
      switch(event):
        canonical_text → updateLastAssistant(canonicalText)
        sql            → updateLastAssistant(sql)
        query_result   → updateLastAssistant(queryResult)
        summary        → updateLastAssistant(content)
        error          → updateLastAssistant(errorMessage)
    onDone() → setStreaming(false)
    onError() → setStreaming(false) + 错误提示
  })

useEffect cleanup → abortRef.current?.abort()   // 组件卸载时清理
```

### 4.3 Providers（SSR 安全）

两个应用的 `Providers` 组件使用 `React.useState` 创建 `QueryClient`，避免 SSR 环境下跨请求共享：

```tsx
const [queryClient] = React.useState(
  () => new QueryClient({ defaultOptions: { queries: { retry: 1 } } })
);
```

---

## 5. 后端目录结构（实际）

```
chatbi/server/
├── app/
│   ├── main.py                    # FastAPI 入口 + CORS + 中间件注册
│   ├── database.py                # AsyncSession + engine 配置
│   ├── config/
│   │   └── settings.py            # pydantic-settings 配置 (env_prefix=CHATBI_)
│   │
│   ├── api/
│   │   ├── auth/routes.py         # login / register / refresh
│   │   ├── consumer/              # chat (SSE), history, favorites, export, feedback
│   │   ├── builder/               # agents, prompts, datasources, sql_examples,
│   │   │                          #   semantic_layer, metadata, evaluation, publish
│   │   └── admin/                 # users, roles, policies, tenants, audit_logs
│   │
│   ├── core/
│   │   ├── auth/                  # auth.py (JWT+bcrypt), deps.py (CurrentUser/DBSession)
│   │   ├── nl2sql/                # pipeline.py + 9 子模块
│   │   ├── dag_engine/            # executor.py + ir.py + 7 节点处理器
│   │   ├── semantic_engine/       # engine.py + 4 子模块
│   │   ├── llm_gateway/           # gateway.py + failover + rate_limiter + metering
│   │   ├── permission/            # rbac + abac + sql_rewriter + allowlist + schema_filter
│   │   ├── retrieval/             # embedder + indexer + searcher + reranker
│   │   └── sandbox/               # manager.py (规划 Docker 沙箱)
│   │
│   ├── middleware/                 # chain.py + input/output_guardrail + rate_limit
│   │                              #   + token_budget + audit_metering
│   ├── models/                    # 13 个 SQLModel 模型文件
│   └── services/
│       └── seed.py                # 开发环境种子数据
│
├── tests/                         # 134 个测试用例 (8 个测试文件)
├── alembic/                       # 数据库迁移
├── pyproject.toml                 # 依赖 + hatch 构建配置
├── pytest.ini                     # pytest asyncio_mode=auto
├── Dockerfile
└── .env.example
```

---

## 6. 数据模型（25 张表）

已通过 SQLModel 定义的核心模型：

| 模型文件 | 表 | 说明 |
|---------|-----|------|
| `tenant.py` | tenants | 租户 |
| `user.py` | users, roles, user_roles | 用户、角色、角色分配 |
| `policy.py` | data_policies, role_policies | 数据权限策略 |
| `datasource.py` | datasources | 数据源连接 |
| `semantic.py` | semantic_models, semantic_model_versions, semantic_metrics, semantic_relationships, semantic_calculated_fields | 语义层 |
| `conversation.py` | conversations, messages | 对话历史 |
| `agent.py` | agents, agent_versions | Agent 定义 |
| `prompt.py` | prompt_templates, prompt_versions | Prompt 模板 |
| `sql_example.py` | sql_examples | SQL 样例 |
| `knowledge.py` | knowledge_documents, knowledge_chunks | 知识库 |
| `evaluation.py` | evaluation_sets, evaluation_cases, evaluation_runs | 评测 |
| `audit.py` | audit_logs | 审计日志 |
| `publish.py` | publish_requests | 发布审批 |

---

## 7. 部署

### 7.1 开发环境 (Docker Compose)

```yaml
services:
  postgres:       # PostgreSQL 16 + pgvector 扩展
  redis:          # Redis 7
  minio:          # MinIO (S3 兼容对象存储)
  api-server:     # FastAPI (uvicorn)
  consumer-app:   # Next.js dev server (:3000)
  builder-app:    # Next.js dev server (:3001)
```

### 7.2 配置管理

所有配置通过环境变量注入（前缀 `CHATBI_`），支持 `.env` 文件：

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `CHATBI_DATABASE_URL` | `postgresql+asyncpg://...` | 主数据库 |
| `CHATBI_REDIS_URL` | `redis://localhost:6379/0` | Redis |
| `CHATBI_JWT_SECRET` | `change-me-in-production` | ⚠️ 必须在生产环境修改 |
| `CHATBI_DEFAULT_LLM_MODEL` | `deepseek/deepseek-chat` | 默认 LLM |
| `CHATBI_EMBEDDING_MODEL` | `BAAI/bge-m3` | Embedding 模型 |
| `CHATBI_RATE_LIMIT_RPM` | `60` | 每用户每分钟请求数 |

---

## 8. 已知问题与改进计划

### 已解决的关键问题（v0.4）

| 问题 | 解决方案 |
|------|---------|
| ~~Admin/Builder 路由缺少 RBAC 鉴权~~ | `require_permission()` 依赖注入 |
| ~~数据源密码明文返回 API~~ | `_mask_connection_config()` 脱敏 |
| ~~多轮对话 history 未传入~~ | chat API 加载 conversation history |
| ~~SQL 生成/执行失败无修复~~ | `repair_sql()` 自修复循环（最多 2 次） |
| ~~中间件 guardrail/rate_limit 未接入~~ | 集成到 `ChatBIMiddlewareChain` |
| ~~ChartRenderer 未使用~~ | 接入聊天页面 + 自动推荐图表 |
| ~~反馈链路断裂~~ | 聊天页面 👍/👎 按钮 + feedback API |
| ~~LangFuse 未接入~~ | `tracing.py` 集成到 LLM Gateway |
| ~~DAG 串行执行~~ | `_topo_layers()` + `asyncio.gather` 并行 |
| ~~Checkpoint 未集成~~ | `DAGExecutor` 接受 `CheckpointManager` |
| ~~审计不入库~~ | 聊天查询自动调用 `log_audit()` |

### 仍需改进（V1.0）

| 问题 | 影响 | 优先级 |
|------|------|--------|
| publish 审核缺少 tenant_id 隔离 | 跨租户审核风险 | P0 |
| 13+ model 文件使用 `datetime.utcnow` | Python 3.12+ 废弃警告 | P1 |
| ~~前端无路由鉴权守卫~~ | ~~未认证用户可访问保护页面~~ | ✅ 已修复 |
| ~~refresh_token 未使用~~ | ~~token 过期后无恢复~~ | ✅ 已修复（api-client 自动刷新） |
| ~~多个 Builder 页面按钮无 handler~~ | ~~新建 Agent 调试运行等无法操作~~ | ✅ 已修复 |
| ~~语义层/Agent 编辑器保存丢失画布编辑~~ | ~~视觉编辑不生效~~ | ✅ 已修复（从 nodes/edges 构建 JSON） |

### 架构改进（V1.5+）

| 改进 | 说明 |
|------|------|
| Redis 限流替换内存 Token Bucket | 支持多 worker / 多实例 |
| Docker 沙箱替换受限 builtins | 更强隔离 |
| MCP Server 暴露语义层 | 供外部 AI Agent 调用 |
| 多 Agent 协作（Orchestrator 模式） | sub_agent 节点类型 |
| 多候选 SQL 投票 | 多路生成 + 执行一致性投票 |
| LLM Streaming Failover | llm_stream 增加 with_failover 支持 |
