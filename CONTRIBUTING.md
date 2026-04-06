# Contributing to ChatBI

感谢你对 ChatBI 的关注！以下指南帮助你快速参与贡献。

## 开发环境搭建

### 前提条件

- Docker & Docker Compose
- Python 3.11+
- Node.js 18+ & pnpm 9+

### 1. 启动基础设施

```bash
docker compose up -d
```

### 2. 启动后端

```bash
cd server
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

### 3. 启动前端

```bash
pnpm install
pnpm dev:consumer   # → http://localhost:3000
pnpm dev:builder    # → http://localhost:3001
```

**默认账号**：`admin@chatbi.com` / `admin123`（DEBUG 模式下自动创建）

## 代码规范

### 后端 (Python)

- 使用 `ruff` 或 `flake8` 检查代码风格
- 所有新功能请添加对应测试（`server/tests/`）
- 异步优先：所有数据库操作使用 `async/await`

### 前端 (TypeScript)

- 遵循项目现有的 Ant Design + Next.js App Router 模式
- 共享组件放在 `packages/ui/`
- API 调用通过 `@chatbi/api-client` 的 hooks

## 提交 PR 流程

1. Fork 仓库并创建特性分支：`git checkout -b feat/your-feature`
2. 编写代码并确保测试通过：
   ```bash
   cd server && pytest -v
   pnpm type-check
   ```
3. 提交有意义的 commit message（推荐 [Conventional Commits](https://www.conventionalcommits.org/)）
4. 推送并创建 Pull Request

## Commit Message 规范

```
feat: 添加新功能
fix: 修复 bug
docs: 文档更新
refactor: 代码重构
test: 添加或修改测试
chore: 构建/工具链变更
```

## 项目结构

详见 [ARCHITECTURE.md](docs/ARCHITECTURE.md)。

## 问题反馈

- Bug 报告请使用 [Bug Report](.github/ISSUE_TEMPLATE/bug_report.md) 模板
- 新功能建议请使用 [Feature Request](.github/ISSUE_TEMPLATE/feature_request.md) 模板

## License

贡献代码即表示你同意将其在 [Apache License 2.0](LICENSE) 下发布。
