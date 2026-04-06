# ChatBI 产品需求文档 (PRD)

> 版本：v0.4 | 更新日期：2026-04-05
>
> v0.4 变更：实现竞品对标改进（多轮对话、SQL 自修复、RBAC、图表推荐、反馈闭环、推荐问题、LangFuse 追踪、DAG 并行执行）

---

## 1. 产品概述

### 1.1 产品定位

ChatBI 是一款面向企业的对话式商业智能平台。业务用户通过自然语言提问获取数据洞察，数据工程师通过可视化画布编排 Agent 管线并维护语义层模型来保障 NL2SQL 准确率。

### 1.2 核心价值

| 目标用户 | 价值主张 |
|---------|---------|
| 业务用户 | 零 SQL 门槛获取数据，对话即分析 |
| 数据工程师 | 语义层建模 + 可视化 Agent 编排，系统化提升 NL2SQL 准确率 |
| 企业管理者 | 数据权限可控、操作可审计、成本可量化 |

### 1.3 核心设计理念

| 理念 | 来源 | 说明 |
|------|------|------|
| **语义层驱动** | WrenAI | 业务指标、JOIN 路径、计算字段用可执行语义模型定义，从源头减少 LLM 猜测 |
| **多 Agent 协作** | 阿里百炼 | 复杂任务由多个专业 Agent 协作完成 |
| **规范文本中间层** | 阿里百炼 | NL → 结构化意图表示 → SQL，提升可解释性和可调试性 |
| **纵深中间件链** | DeerFlow | 请求经过多步中间件处理（安全护栏、Token 预算、沙箱隔离等） |
| **画布编排 + JSON IR** | 自研 | 前端画布直出 JSON → 后端确定性执行 |

### 1.4 产品形态

双端分离架构：

- **Consumer 端**（`app.chatbi.com`）：面向业务用户的对话 + 可视化界面
- **Builder 端**（`builder.chatbi.com`）：面向数据工程师的语义层建模 + Agent 编排 + 管理后台

---

## 2. 用户角色

| 角色 | 端 | 说明 | MVP 状态 |
|------|---|------|---------|
| Tenant Admin | Builder | 租户级管理 | ✅ 已实现（用户/角色管理 API） |
| Builder - 语义层建模者 | Builder | 维护语义模型 | ✅ 已实现（语义层编辑器 UI + 引擎） |
| Builder - Agent 创建者 | Builder | 创建/编辑 Agent workflow | ✅ 已实现（画布编排 UI + DAG 引擎） |
| Builder - 数据管理者 | Builder | 管理数据源、元数据、SQL 样例 | ✅ 已实现（CRUD API + UI） |
| Consumer - 标准用户 | Consumer | 对话提问 | ✅ 已实现（聊天 UI + NL2SQL Pipeline） |
| Super Admin | Builder | 平台级管理 | 🔲 未实现 |
| Builder - 评测管理者 | Builder | 管理评测集 | ⚠️ 部分（数据模型 + UI 骨架） |
| Consumer - 只读用户 | Consumer | 只读 Dashboard | 🔲 未实现 |

> **注意**：MVP 阶段已实现 `require_permission()` 依赖注入，可在路由级强制 RBAC 鉴权。目前已应用于部分 Admin/Builder 路由，后续将覆盖所有受保护端点。

---

## 3. 功能需求

### 3.1 Consumer 端

#### M1 - 对话查询（P0）

| 功能 | 描述 | MVP 状态 |
|------|------|---------|
| 自然语言提问 | 输入框输入业务问题，获得数据结果 | ✅ |
| 流式输出 | SSE 流式展示每个 pipeline 步骤的进度 | ✅ |
| SQL 展示 | 可折叠查看生成的 SQL | ✅ |
| 规范文本展示 | 展示结构化意图，支持编辑修正后重新查询 | ✅ |
| 结果表格 | 查询结果以表格形式展示 | ✅ |
| 结果解读 | 对查询结果做自然语言摘要 | ✅ |
| 多轮对话 | 支持追问、上下文指代消解 | ✅（history 传入 pipeline） |
| 智能图表 | 根据数据自动推荐图表类型（折线/柱状/饼图） | ✅ |
| 澄清反问 | 问题模糊时系统返回澄清引导 | ✅ |
| 推荐问题 | 基于语义模型自动生成推荐问题 | ✅ |
| 结果反馈 | 每条结果 👍/👎 反馈 | ✅ |
| SQL 自修复 | 生成/执行失败时自动修复（最多 2 次） | ✅ |

#### M2 - 收藏与历史（P1）

| 功能 | 描述 | MVP 状态 |
|------|------|---------|
| 对话历史 | 按时间线查看所有历史对话 | ⚠️ UI 页面已创建，API 待补充 |
| 查询收藏 | 收藏常用查询 | ⚠️ UI 页面已创建，API 待补充 |

#### M3 - Dashboard（P2）

全部 🔲 未实现。

#### M4 - 导出 & 反馈（P1）

| 功能 | 描述 | MVP 状态 |
|------|------|---------|
| 结果反馈 | 标记正确/错误 | 🔲（数据模型已支持 feedback 字段） |
| 数据导出 | CSV / Excel | 🔲 |

---

### 3.2 Builder 端

#### M5 - 语义层建模（P0）

| 功能 | 描述 | MVP 状态 |
|------|------|---------|
| 语义模型编辑器 | ReactFlow 可视化编辑语义模型 | ✅（节点拖拽 + JSON 序列化） |
| 指标定义 | SQL 表达式定义指标 | ✅（引擎层 resolve_metrics） |
| 计算字段 | 派生字段定义 | ✅（model_parser 解析） |
| JOIN 关系建模 | 表间关联关系 | ✅（join_resolver 自动推导） |
| 语义模型版本管理 | 版本历史 | ⚠️ 数据模型已有 version 字段 |
| Allowlist 安全边界 | 语义层只暴露已定义对象 | ✅（allowlist.py + semantic_allowlist.py） |

> ~~已知问题~~：语义层编辑器的保存已修复，现在从画布 nodes/edges 构建最新 JSON 再提交。

#### M6 - 画布 Agent 编排（P0）

| 功能 | 描述 | MVP 状态 |
|------|------|---------|
| 可视化画布 | ReactFlow 拖拽式节点编排 | ✅ |
| 节点类型 | LLM 调用 / 向量检索 / SQL 执行 / 条件分支 / 代码脚本 / 人工审核 / 语义层查询 | ✅（7 种节点处理器） |
| 连线与数据流 | 节点间变量引用（$node_id.key） | ✅ |
| 条件分支 | 基于 AST 安全表达式求值 | ✅（_safe_eval 替代 eval） |
| 调试运行 | 单步执行 + 流式事件输出 | ✅（execute_streaming） |
| 节点配置面板 | 侧边栏配置 | ⚠️ UI 存在但"应用"按钮无 handler |
| 并行分支 / 循环节点 | 多节点并行执行 | 🔲 |
| 子 Agent 调用 | Agent 嵌套协作 | 🔲 |

> ~~已知问题~~：Agent 编辑器的保存和调试运行按钮已修复。

#### M7 - Prompt 版本管理（P0）

| 功能 | 描述 | MVP 状态 |
|------|------|---------|
| Prompt 编辑器 | 支持 Jinja2 模板变量 | ✅（template 字段 + Jinja2 渲染） |
| 版本历史 | 每次保存自动生成版本号 | ✅（PromptVersion 模型） |
| 版本回滚 | 回滚到历史版本 | ⚠️ 数据支持，UI 未实现 |

#### M8 - 数据源管理（P0）

| 功能 | 描述 | MVP 状态 |
|------|------|---------|
| 数据源接入 | PostgreSQL（MVP 仅支持 asyncpg） | ✅ |
| 连接测试 | 验证连通性 | ✅（test_connection API） |
| Schema 同步 | 拉取目标库表结构 | ✅（sync_schema API） |

> **已知问题**：sync_schema 使用同步 `create_engine` 会阻塞异步事件循环；get_datasource 返回明文连接凭据。

#### M9 - 元数据管理（P0）

| 功能 | 描述 | MVP 状态 |
|------|------|---------|
| 表/字段描述维护 | 中文业务描述 | ✅（API + UI） |
| 枚举值映射 | 字段值业务含义 | ✅（column_metadata.enum_values） |
| 自动向量化 | 描述变更触发 embedding 更新 | ✅（indexer.py） |

#### M10 - 知识库管理（P1）

⚠️ 数据模型已定义（knowledge_documents + knowledge_chunks），API 和 UI 未实现。

#### M11 - SQL 样例管理（P0）

| 功能 | 描述 | MVP 状态 |
|------|------|---------|
| 样例 CRUD | 添加问题/SQL/说明 | ✅ |
| 自动向量化 | 样例变更自动更新 embedding | ✅ |
| 召回测试 | 输入查询预览 top-k 匹配 | ✅（recall_test API） |

#### M12 - 评测体系（P1）

| 功能 | 描述 | MVP 状态 |
|------|------|---------|
| 评测集管理 | 维护评测集合 | ⚠️ 数据模型已定义，UI 骨架已创建 |
| 一键评测 / 评测报告 | 全量评测 | 🔲 |

#### M13 - 发布管理（P1）

| 功能 | 描述 | MVP 状态 |
|------|------|---------|
| 发布审批 | Builder 提交 → Admin 审核 | ✅（API 实现） |

> **已知问题**：review_publish 未验证 tenant_id，存在跨租户审核风险。

#### M14 - 用户与权限管理（P0）

| 功能 | 描述 | MVP 状态 |
|------|------|---------|
| 用户管理 | CRUD + 密码哈希（bcrypt） | ✅ |
| 角色管理 | 角色 CRUD + 角色分配 | ✅ |
| JWT 认证 | access_token + refresh_token | ✅ |
| 数据权限策略 | ABAC 行过滤 + 列脱敏 + SQL 改写 | ✅ |
| 语义层 Allowlist | 权限与语义层联动 | ✅ |
| RBAC 路由级鉴权 | Admin/Builder 路由权限检查 | ✅（require_permission 依赖注入） |

#### M15 - 监控与审计（P1）

| 功能 | 描述 | MVP 状态 |
|------|------|---------|
| 操作审计日志 | 记录操作日志 | ✅ 聊天查询自动审计入库 |
| LLM 调用监控 | Token 消耗统计 | ✅ loguru + LangFuse 可选追踪 |

---

## 4. 非功能需求

| 维度 | 要求 | MVP 状态 |
|------|------|---------|
| 性能 | 简单查询端到端 <5s | ⚠️ 取决于 LLM 响应时间 |
| 安全 | 语义层 Allowlist + 中间件安全护栏 + SQL AST 校验 + 脚本沙箱 | ✅ 核心已实现 |
| 多租户 | 数据隔离 (tenant_id) | ✅ |
| 可扩展 | 模型 Provider 可扩展（LiteLLM） | ✅ |

---

## 5. 里程碑规划

| 阶段 | 周期 | 交付内容 | 状态 |
|------|------|---------|------|
| **MVP** | 8 周 | NL2SQL 对话 + 语义层引擎 + 画布编排 + 元数据管理 + 基础认证 | ✅ **已完成** |
| **V1.0** | +6 周 | RBAC 鉴权 + 评测体系 + 知识库 + 完整权限 + 发布审批加固 | 📋 计划中 |
| **V1.5** | +4 周 | Dashboard + 图表推荐 + 多 Agent 协作 + SSO | 📋 计划中 |
| **V2.0** | +6 周 | 灰度发布 + A/B Testing + MCP Server + API 开放 | 📋 计划中 |

---

## 6. 权限体系设计

### 6.1 权限模型：RBAC + ABAC + 语义层 Allowlist

```
RBAC (角色 → 功能)                      [MVP: ✅ require_permission() 依赖注入]
  角色 ──→ 功能权限集合

ABAC (属性 → 数据)                      [MVP: ✅ 已实现]
  用户属性 ──→ 数据权限规则 (行过滤/列屏蔽)
  行过滤值使用 SQL 转义防注入

Semantic Allowlist (语义层 → LLM 可见性)  [MVP: ✅ 已实现]
  语义层只暴露已定义对象 ──→ LLM 不知道未定义的表/列存在
```

### 6.2 数据权限策略示例

```json
{
  "policy_id": "policy_east_region_viewer",
  "rules": {
    "allowed_datasources": ["ds_east_business"],
    "semantic_layer_scope": {
      "allowed_models": ["customers", "orders"],
      "denied_models": ["salary_details"]
    },
    "row_filters": {
      "orders": ["region = ${region}"]
    },
    "column_masks": {
      "customers.phone": { "method": "phone_mask" },
      "customers.email": { "method": "email_mask" }
    }
  }
}
```

> MVP 实现中，`${region}` 等占位符会被 SQL 转义后的用户属性值替换（`_sql_escape` 防注入）。

### 6.3 权限执行链路

1. **网关层**：JWT 校验 + 角色判定（FastAPI Depends）
2. **语义层裁剪**：根据用户权限动态裁剪语义模型（allowlist.py）
3. **Schema Linking**：仅在裁剪后的语义层范围内检索
4. **SQL 改写**：行级过滤注入 + 列级脱敏注入（sql_rewriter.py — 使用 sqlglot AST）
5. **执行层**：READ-ONLY 账号 + Timeout + Row Limit

---

## 7. 安全设计

### 7.1 中间件安全链

MVP 实现为单一 `ChatBIMiddlewareChain`，步骤分布如下：

| 步骤 | 中间件 | MVP 状态 |
|:----:|--------|---------|
| 1 | **认证鉴权** | ✅ FastAPI Depends (get_current_user) |
| 2 | **租户隔离** | ✅ FastAPI Depends (get_current_tenant_id) |
| 3 | **功能权限 (RBAC)** | ✅ `require_permission()` 依赖注入（部分路由已接入） |
| 4 | **输入安全护栏** | ✅ input_guardrail.py（注入检测 + 危险模式过滤） |
| 5 | **Token 预算管理** | ⚠️ 存根（永远返回 True） |
| 6 | **语义层权限裁剪** | ✅ 在 NL2SQL pipeline 中应用 |
| 7 | **请求限流** | ✅ rate_limit.py（内存 Token Bucket，生产需换 Redis） |
| 8 | **核心业务执行** | ✅ |
| 9 | **输出安全护栏** | ✅ output_guardrail.py（PII 检测 + SQL 安全校验） |
| 10 | **审计日志** | ⚠️ 仅日志输出，未持久化到数据库 |

> **注意**：步骤 4/5/6/7 的已实现函数未全部接入 middleware chain，部分在 NL2SQL pipeline 内部调用。

### 7.2 SQL 安全：四层纵深防御

| 层级 | 防御措施 | MVP 状态 |
|------|---------|---------|
| Layer 1 - 输入检测 | 正则检测危险模式 + 注入检测 | ✅ input_guardrail.py |
| Layer 2 - SQL 静态分析 | sqlglot AST 解析，白名单只允许 SELECT，禁止 DDL/DML/危险函数 | ✅ sql_validate.py |
| Layer 3 - 字符串级检查 | 去除注释后检查禁止关键词、多语句 | ✅ output_guardrail.check_sql_safety |
| Layer 4 - 数据库层 | READ-ONLY 账号 + timeout + max_rows | ✅ sql_exec.py (timeout=30s, max_rows=10000) |

### 7.3 脚本执行沙箱

MVP 采用受限 builtins 方案（非 RestrictedPython 库）：
- 禁止 `import`、`type`、`isinstance` 等可用于沙箱逃逸的能力
- 仅暴露安全内置函数：`len`, `range`, `str`, `int`, `float`, `list`, `dict`, `bool`, `sum`, `min`, `max`, `sorted`, `enumerate`, `zip`, `round`, `abs`
- 允许 `json` 模块
- `result` 返回值强制为 `dict` 类型

### 7.4 表达式安全求值

DAG 引擎的条件分支和 edge condition 使用自研 `_safe_eval()` 替代 `eval()`：
- 基于 Python `ast` 模块解析表达式为 AST
- 仅支持比较、布尔操作、常量、变量引用
- 不支持函数调用、属性访问、索引操作
- 阻止 `__import__`、`__class__` 等沙箱逃逸攻击

---

## 8. 测试覆盖

MVP 已建立 **134 个后端单元测试**（全部通过），覆盖：

| 模块 | 测试数 | 覆盖内容 |
|------|--------|---------|
| DAG 引擎 | 20 | safe_eval、IR 解析、执行器、cycle 检测、streaming |
| 条件节点 | 6 | 表达式求值、安全防护 |
| 脚本节点 | 9 | 沙箱隔离、import 阻止、类型验证 |
| SQL 验证 | 15 | SELECT 白名单、DDL/DML 阻止、危险函数 |
| 权限模块 | 16 | ABAC 策略、SQL 注入防护、行过滤注入、列脱敏 |
| 中间件 | 18 | 输入/输出守卫、PII 检测、限流 |
| 认证 | 8 | 密码哈希、JWT 创建/解码/篡改检测 |
| LLM Gateway | 7 | Failover 重试、Rate Limiter |
| 语义层引擎 | 15 | 模型解析、指标解析、JOIN 推导、Reranker |
| Workflow IR | 6 | 完整/最小/空输入解析 |

前端测试（api-client 包）已编写 16 个用例，需安装 Node.js 后运行。
