# CLAUDE.md — 项目说明

## 项目简介

模块化多智能体辅助学习系统，基于 LangGraph + MCP + React 构建。
详见 `specs/0001-spec.md`（规格）和 `specs/0002-design.md`（详细设计）。

## 技术栈

- **后端**：Python 3.12 / FastAPI ^0.135 / LangGraph ^1.1 / MCP SDK ^1.26
- **前端**：React 19 / TypeScript / @xyflow/react ^12.10 / Zustand
- **数据库**：PostgreSQL 17 / Qdrant ^1.17 / Redis 7.4
- **部署**：Docker Compose

## 目录结构

```
backend/    # FastAPI + LangGraph + MCP Servers
frontend/   # React SPA
infra/      # Docker Compose / Nginx 配置
specs/      # 规格文档与设计文档
```

## 常用命令

```bash
# 启动全部服务
docker compose -f infra/docker-compose.yml up -d

# 后端开发模式
cd backend && fastapi dev app/main.py

# 前端开发模式
cd frontend && npm run dev

# 数据库迁移
cd backend && alembic upgrade head

# 运行后端测试
cd backend && pytest tests/
```

## 编码约定

- 后端用 `async/await`，禁止同步阻塞 I/O
- 所有 LangGraph StateGraph 的 `TypedDict` 定义放在 `agents/shared_state.py`
- Qdrant 查询必须携带 `user_id` 过滤，禁止裸查询
- 环境变量通过 `app/core/config.py`（Pydantic Settings）读取，禁止 `os.getenv` 散落各处
- 提交前运行 `ruff check` 和 `mypy`

## 注意事项

- `.env` 文件禁止提交到 Git（已加入 `.gitignore`）
- MCP Server 以 `stdio` transport 运行，由 Celery Worker 以子进程方式启动
- 飞书 Webhook 必须在 3 秒内返回 200，重度计算通过 Celery 异步处理
