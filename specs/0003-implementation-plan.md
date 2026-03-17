# 模块化多智能体辅助学习系统 — 实施计划

> 文档编号：0003-implementation-plan
> 基准设计：[0002-design.md](./0002-design.md)
> 编写日期：2026-03-16
> 状态：草稿 v1.0

---

## 目录

1. [实施策略与原则](#1-实施策略与原则)
2. [阶段总览](#2-阶段总览)
3. [Phase 0 — 基础设施与项目骨架](#phase-0--基础设施与项目骨架)
4. [Phase 1 — 后端核心基础](#phase-1--后端核心基础)
5. [Phase 2 — MCP 服务层](#phase-2--mcp-服务层)
6. [Phase 3 — LangGraph Agent 工作流](#phase-3--langgraph-agent-工作流)
7. [Phase 4 — 前端基础工程](#phase-4--前端基础工程)
8. [Phase 5 — 前端核心功能页面](#phase-5--前端核心功能页面)
9. [Phase 6 — 飞书集成](#phase-6--飞书集成)
10. [Phase 7 — 集成联调与端到端测试](#phase-7--集成联调与端到端测试)
11. [Phase 8 — 可观测性与生产加固](#phase-8--可观测性与生产加固)
12. [任务依赖总图](#12-任务依赖总图)
13. [风险登记册](#13-风险登记册)

---

## 1. 实施策略与原则

### 1.1 总体策略

采用**纵向切片（Vertical Slice）**方式推进，每个 Phase 结束时均应有可运行的端到端能力，而非分层堆砌最后集成。

```mermaid
graph LR
    P0["Phase 0\n基础设施"] --> P1["Phase 1\n后端核心"]
    P1 --> P2["Phase 2\nMCP 服务"]
    P1 --> P4["Phase 4\n前端基础"]
    P2 --> P3["Phase 3\nAgent 工作流"]
    P4 --> P5["Phase 5\n前端功能"]
    P3 & P5 --> P6["Phase 6\n飞书集成"]
    P3 & P5 --> P7["Phase 7\n联调测试"]
    P7 --> P8["Phase 8\n生产加固"]
```

### 1.2 开发原则

- **最小可验证**：每个任务（Task）完成后均有明确的验收标准（DoD）
- **Mock 先行**：Agent 开发时先用 Mock LLM 跑通状态图，再接入真实模型
- **数据隔离必须从第一天起**：Qdrant 查询从第一个 API 起就带 `user_id` 过滤
- **禁止硬编码**：所有密钥、模型名、阈值均走 `core/config.py` 读取环境变量
- **先写测试骨架**：每个 Agent 和 Service 文件创建时同步创建对应的测试文件

### 1.3 分支策略

```
main          ← 仅通过 PR 合并，保持可部署
develop       ← 集成分支
feature/P0-*  ← Phase 0 的具体任务分支
feature/P1-*  ← Phase 1 …以此类推
```

---

## 2. 阶段总览

```mermaid
gantt
    title 实施计划甘特图（以周为单位）
    dateFormat  YYYY-MM-DD
    section 基础设施
        Phase 0 基础设施与骨架       :p0, 2026-03-17, 5d
    section 后端
        Phase 1 后端核心基础          :p1, after p0, 7d
        Phase 2 MCP 服务层            :p2, after p1, 5d
        Phase 3 Agent 工作流          :p3, after p2, 10d
    section 前端
        Phase 4 前端基础工程          :p4, after p0, 5d
        Phase 5 前端核心功能          :p5, after p4, 10d
    section 集成
        Phase 6 飞书集成              :p6, after p3, 5d
        Phase 7 联调与端到端测试      :p7, after p5, 7d
        Phase 8 可观测性与生产加固    :p8, after p7, 5d
```

| Phase | 主要产出 | 关键验收标准 |
|-------|----------|-------------|
| 0 | Docker 环境 + 项目骨架 | `docker compose up` 全服务启动无报错 |
| 1 | FastAPI + Auth + DB | JWT 登录注册 + Qdrant Collection 创建成功 |
| 2 | 3 个 MCP Server | 单独运行每个 Server 工具调用返回正确结果 |
| 3 | 4 个 LangGraph StateGraph | Mock LLM 下全流程跑通；真实 LLM 下研究 Agent 产出报告 |
| 4 | 前端路由 + 认证 + API Client | 登录页可用；Token 自动刷新正常 |
| 5 | 研究/费曼/导图三个核心页面 | 发起研究 → 导图渲染；费曼对话 20 轮无异常 |
| 6 | 飞书卡片推送与回调 | 复习提醒卡片送达；按钮点击触发工作流 |
| 7 | 端到端测试套件 | 核心流程 E2E 测试通过率 ≥ 90% |
| 8 | 可观测性 + 错误处理 | LangSmith 可查所有 Agent run；告警规则生效 |

---

## Phase 0 — 基础设施与项目骨架

### 目标

在本地一条命令拉起所有依赖服务，并建立前后端项目的空骨架。

### 任务列表

#### T0.1 — Docker Compose 基础环境

**文件**：`infra/docker-compose.yml`、`infra/dockerfiles/`、`infra/nginx/nginx.conf`

**工作内容**：
- 编写 `docker-compose.yml`，包含服务：`postgres:17`、`redis:7.4`、`qdrant:v1.17`、`nginx:1.27`
- 编写 `Dockerfile.backend`（Python 3.12 slim，安装 `uv`）
- 编写 `Dockerfile.frontend`（node:22-alpine，多阶段构建）
- 编写 Nginx 配置，代理 `/api` → fastapi:8000，`/` → frontend:5173

**验收标准（DoD）**：
```bash
docker compose -f infra/docker-compose.yml up -d
# postgres, redis, qdrant 容器均为 healthy 状态
docker compose ps  # 全绿
```

---

#### T0.2 — 后端项目骨架初始化

**文件**：`backend/` 目录结构全部创建

**工作内容**：
- 用 `uv init` 初始化项目，写入 `pyproject.toml`（含所有依赖版本）
- 创建 `app/core/config.py`（Pydantic `BaseSettings`，读取所有环境变量）
- 创建 `app/main.py`（空 FastAPI 应用，挂载 CORS、健康检查路由 `GET /health`）
- 创建 `app/core/database.py`（AsyncEngine + AsyncSession 工厂）
- 创建所有空模块文件（`__init__.py` + 占位注释）
- 创建 `.env.example`

**验收标准**：
```bash
cd backend && fastapi dev app/main.py
curl http://localhost:8000/health  # → {"status": "ok"}
```

---

#### T0.3 — 前端项目骨架初始化

**文件**：`frontend/` 目录结构

**工作内容**：
- `npm create vite@latest frontend -- --template react-ts`
- 安装依赖：`@xyflow/react`、`zustand`、`@tanstack/react-query`、`@dagrejs/dagre`、`elkjs`、`tailwindcss`
- 配置 Tailwind CSS v4
- 创建 `src/lib/api-client.ts`（基于 `fetch` 的基础封装，含 JWT 注入）
- 创建所有空页面和 Store 文件

**验收标准**：
```bash
cd frontend && npm run dev
# 浏览器打开 http://localhost:5173 显示占位页面，无 TS 报错
```

---

#### T0.4 — 数据库迁移基础

**文件**：`backend/alembic/`、`backend/app/models/orm.py`

**工作内容**：
- `alembic init alembic`，配置 `env.py` 使用 SQLAlchemy async engine
- 在 `orm.py` 中定义 6 张表的 SQLAlchemy ORM 模型（参考设计文档 §9.1）
- 生成并执行第一个迁移脚本 `0001_initial_schema.py`

**验收标准**：
```bash
alembic upgrade head
# PostgreSQL 中 6 张表均创建成功
psql -c "\dt"  # 列出所有表
```

---

## Phase 1 — 后端核心基础

### 目标

完成用户认证系统和数据访问基础层，是所有 Agent 工作流的安全底座。

### 任务列表

#### T1.1 — JWT 认证系统

**文件**：`app/core/security.py`、`app/services/auth_service.py`、`app/routers/auth.py`、`app/models/schemas.py`

**工作内容**：
- `security.py`：实现 `create_access_token()`、`create_refresh_token()`、`verify_token()` （PyJWT ^2.10）
- `auth_service.py`：`register_user()`、`login_user()`（bcrypt 密码哈希）、`logout_user()`（Redis 黑名单）
- `routers/auth.py`：`POST /auth/register`、`POST /auth/login`、`POST /auth/refresh`、`POST /auth/logout`
- `dependencies.py`：`get_current_user` Depends，从 Bearer Token 提取 user_id
- 编写单元测试：`tests/unit/test_auth.py`

**验收标准**：
```bash
# 注册
curl -X POST /auth/register -d '{"email":"test@test.com","password":"123456"}'
# 登录获得 token
curl -X POST /auth/login -d '{"email":"test@test.com","password":"123456"}'
# 使用 token 访问受保护路由
curl -H "Authorization: Bearer <token>" /api/knowledge/map  # 200（暂时返回空）
# 使用过期/错误 token
curl -H "Authorization: Bearer bad" /api/knowledge/map  # 401
```

---

#### T1.2 — Qdrant 向量服务封装

**文件**：`app/services/vector_service.py`

**工作内容**：
- 初始化 `AsyncQdrantClient`
- `ensure_user_collection(user_id)` — 确保用户 Collection 存在（幂等创建）
- `search_knowledge(query, user_id, top_k, include_public)` — 带强制 user_id 过滤的语义搜索
- `store_knowledge_idempotent(content, document_id, user_id, metadata)` — 幂等写入（先查 document_id）
- `check_knowledge_empty(user_id)` — 冷启动检测
- 编写集成测试：`tests/integration/test_vector_service.py`（需真实 Qdrant 实例）

**验收标准**：
```python
# 测试：写入 → 查询 → 命中
await store_knowledge_idempotent("量子计算基础", "doc-001", "user-1", {...})
results = await search_knowledge("量子计算", "user-1", top_k=5)
assert len(results) > 0
# 测试：跨用户隔离
results = await search_knowledge("量子计算", "user-2", top_k=5)
assert len(results) == 0  # user-2 无数据
```

---

#### T1.3 — BKT 服务实现

**文件**：`app/services/bkt_service.py`

**工作内容**：
- `initialize_bkt_state(user_id, knowledge_node_id, domain_level)` — 创建初始 BKT 记录（先验参数）
- `update_bkt(user_id, knowledge_node_id, score: float)` — 贝叶斯后验更新 P(L_t)，带乐观锁（version 字段）
- `get_bkt_state(user_id, knowledge_node_id)` — 查询当前掌握概率
- `check_needs_review(user_id, threshold=0.75)` — 返回低于阈值的知识点列表
- 编写单元测试：`tests/unit/test_bkt_service.py`（纯数学计算，无 DB 依赖）

**BKT 核心更新公式实现**：
```python
def _bayes_update(p_lt_prev, p_t, p_g, p_s, correct: bool) -> float:
    if correct:
        p_obs = p_lt_prev * (1 - p_s) + (1 - p_lt_prev) * p_g
        p_lt_given_obs = (p_lt_prev * (1 - p_s)) / p_obs
    else:
        p_obs = p_lt_prev * p_s + (1 - p_lt_prev) * (1 - p_g)
        p_lt_given_obs = (p_lt_prev * p_s) / p_obs
    return p_lt_given_obs + (1 - p_lt_given_obs) * p_t
```

**验收标准**：
```python
# 连续正确回答后掌握率上升
state = initialize_bkt_state(user_id, node_id, "intermediate")
assert state.p_lt == 0.1
state = update_bkt(user_id, node_id, score=0.9)  # 高分
assert state.p_lt > 0.1
```

---

#### T1.4 — Celery 任务队列基础

**文件**：`app/workers/celery_app.py`、`app/workers/tasks.py`（任务骨架）

**工作内容**：
- 配置 Celery：Redis Broker、Redis Result Backend、JSON 序列化
- 创建三个任务的占位函数（pass 实现）：`run_research_agent`、`run_feynman_turn`、`process_feishu_action`
- 配置任务路由（research 任务优先队列）

**验收标准**：
```bash
celery -A app.workers.celery_app worker --loglevel=info
# Worker 启动，监听 default 队列
celery -A app.workers.celery_app inspect active  # 返回 worker 信息
```

---

#### T1.5 — WebSocket 进度推送基础

**文件**：`app/routers/websocket.py`

**工作内容**：
- `WS /ws/{session_id}` 端点
- `ConnectionManager` 类管理活跃连接 Map
- 订阅 Redis pub/sub channel `progress:{session_id}`
- 工作流完成时通过 Celery 发布消息 → WebSocket 转发至前端

**验收标准**：
```javascript
// 浏览器测试
const ws = new WebSocket("ws://localhost:8000/ws/test-session")
ws.onmessage = e => console.log(e.data)
// 后端发布消息
redis.publish("progress:test-session", '{"pct":50}')
// 浏览器控制台打印 {"pct":50}
```

---

## Phase 2 — MCP 服务层

### 目标

实现三个 MCP Server，使 Agent 可通过标准协议调用知识库、搜索和飞书工具。

### 任务列表

#### T2.1 — 知识库 MCP Server（mcp-kb）

**文件**：`app/mcp_servers/kb_server.py`

**工作内容**：
- 使用 `FastMCP` 框架，transport 为 `stdio`
- 实现工具：`search_knowledge`、`store_knowledge`、`check_knowledge_empty`（详见设计文档 §6.2）
- 内部调用 `vector_service.py`（共享同一 Qdrant 连接）
- 编写工具级测试：`tests/unit/test_kb_server.py`

**验收标准**：
```bash
python app/mcp_servers/kb_server.py
# stdin 输入 MCP list_tools 请求，stdout 返回工具列表
echo '{"method":"tools/list"}' | python app/mcp_servers/kb_server.py
# 返回 search_knowledge, store_knowledge, check_knowledge_empty
```

---

#### T2.2 — 搜索 MCP Server（mcp-search）

**文件**：`app/mcp_servers/search_server.py`

**工作内容**：
- 实现工具：`web_search`（调用 Tavily API）、`fetch_and_parse`（httpx + BeautifulSoup/unstructured）
- 错误处理：Tavily 限流时返回空列表，不抛出异常（Agent 侧降级）
- 配置：API Key 从环境变量读取

**验收标准**：
```python
# 通过 MCP Client 调用工具
result = await mcp_client.call_tool("web_search", {"query": "量子计算入门", "num_results": 3})
assert len(result) == 3
assert "title" in result[0]
assert "url" in result[0]
```

---

#### T2.3 — 飞书 MCP Server（mcp-feishu）

**文件**：`app/mcp_servers/feishu_server.py`、`app/services/feishu_service.py`

**工作内容**：
- `feishu_service.py`：封装飞书 Open API（获取 tenant_access_token、发送消息、更新卡片）
- 实现工具：`send_feishu_card`、`update_feishu_card`
- 卡片 JSON 2.0 模板：复习提醒卡片、研究完成通知卡片
- Webhook 签名验证（`X-Lark-Signature`）

**验收标准**：
```python
# 沙箱环境测试
result = await mcp_client.call_tool("send_feishu_card", {
    "feishu_user_id": "test_user_id",
    "card_json": {...}
})
assert result["message_id"] is not None
```

---

#### T2.4 — MCP Client 统一封装

**文件**：`app/core/mcp_client.py`

**工作内容**：
- 封装 `mcp.ClientSession`，管理三个 Server 的 stdio subprocess 生命周期
- `call_tool(server: str, tool_name: str, args: dict)` 统一入口
- 连接池：每个 Server 保持一个常驻子进程，Celery Worker 启动时初始化

**验收标准**：
```python
client = MCPClient()
await client.initialize()  # 启动三个子进程
result = await client.call_tool("kb", "check_knowledge_empty", {"user_id": "u1"})
assert isinstance(result, bool)
```

---

## Phase 3 — LangGraph Agent 工作流

### 目标

实现四个 StateGraph，先用 Mock LLM 验证状态流转，再接入真实模型。

### 3.1 Mock LLM 基础设施（所有 Agent 共用）

**文件**：`tests/mocks/mock_llm.py`

```python
class MockLLM:
    """可配置响应内容的 Mock LLM，用于 StateGraph 单元测试"""
    def __init__(self, responses: dict[str, str]):
        self.responses = responses  # node_name -> response

    async def ainvoke(self, messages, **kwargs):
        node_name = kwargs.get("node_name", "default")
        return AIMessage(content=self.responses.get(node_name, "mock response"))
```

---

#### T3.1 — 共享状态定义

**文件**：`app/agents/shared_state.py`

**工作内容**：
- 定义 `ResearchState`、`FeynmanState`、`EvalState`、`SummaryState` 四个 TypedDict
- 定义 `thread_id` 生成工具函数
- 定义 `Checkpoint` 配置工厂函数

**验收标准**：
```python
from app.agents.shared_state import ResearchState
state = ResearchState(user_id="u1", thread_id="t1", topic="AI", ...)
# 类型检查通过，mypy 无报错
```

---

#### T3.2 — 深度研究 Agent StateGraph

**文件**：`app/agents/research_agent.py`

**工作内容（按节点顺序实现）**：

1. `check_cold_start` 节点 — 调用 MCP `check_knowledge_empty`，设置 `is_cold_start`
2. `cold_start_notify` 节点 — 通过 Redis pub/sub 推送冷启动提示
3. `generate_plan` 节点 — LLM（PLANNER_MODEL）生成 JSON 格式 DAG 研究计划
4. `map_researchers` 节点 — 按 DAG 拓扑排序分配研究节点
5. `execute_node` 节点 — 调用 Searcher（MCP web_search）+ Researcher（LLM 综合）
6. `check_more_nodes` 条件边 — 检查是否所有节点完成
7. `final_synthesize` 节点 — 综合所有子报告生成总报告（LLM）
8. `store_to_vector_db` 节点 — 调用 MCP `store_knowledge`，幂等写入
9. `wait_index_ready` 节点 — 轮询 Qdrant 确认索引就绪（最多等待 30s）
10. `notify_complete` 节点 — 发布完成事件至 Redis pub/sub
11. 错误处理边：`handle_error` → `skip_node`

**验收标准**：
```python
# Mock LLM 测试
graph = build_research_graph(llm=MockLLM({...}), mcp_client=MockMCPClient())
result = graph.invoke({"topic": "量子计算", "user_id": "u1"}, config=...)
assert result["final_report"] != ""
assert result["stored_vector_ids"] != []

# 真实 LLM 集成测试（手动触发）
# POST /api/research/start → 轮询状态 → 获取报告
```

---

#### T3.3 — 费曼对话 Agent StateGraph

**文件**：`app/agents/feynman_agent.py`

**工作内容（按节点顺序实现）**：

1. `load_context` 节点 — 调用 MCP `search_knowledge` 检索权威内容，填充 `knowledge_context`
2. `wait_user_explanation` 节点 — 等待 `messages` 中出现新的 user 消息（Human-in-the-loop 模式）
3. `student_question` 节点 — 小学生 Agent（SEARCHER_MODEL）基于用户解释生成追问
4. `evaluate_explanation` 节点 — 内部评估用户解释质量（轻量判断：是否有事实错误/僵局）
5. `teacher_intervene` 条件节点 — 发现问题时切入，调用 TEACHER_MODEL 生成纠正提示
6. `check_depth` 条件边 — 检查 `dialog_depth >= max_depth` 或 `session_complete`
7. `trigger_summary` 节点 — 设置 `session_complete=True`，触发总结

**Human-in-the-loop 实现**：
```python
# 使用 LangGraph interrupt() 在 wait_user_explanation 节点暂停
from langgraph.types import interrupt

def wait_user_explanation(state: FeynmanState):
    user_input = interrupt("等待用户输入解释")
    return {"messages": state["messages"] + [{"role": "user", "content": user_input}]}
```

**验收标准**：
```python
# Mock 测试：完整对话流
graph = build_feynman_graph(llm=MockLLM({...}))
# 启动 → 暂停等待用户 → resume → 小学生提问 → 再次暂停 → ...
thread_id = "test-feynman-001"
graph.invoke(initial_state, config={"configurable": {"thread_id": thread_id}})
# graph 在 interrupt 处暂停
graph.invoke(Command(resume="这是我的解释..."), config=...)
# student_question 节点执行，返回追问
```

---

#### T3.4 — 总结 Agent StateGraph

**文件**：`app/agents/summary_agent.py`

**工作内容**：

1. `extract_key_insights` 节点 — LLM 从对话历史中提取核心概念、优质类比、易错点
2. `generate_teaching_note` 节点 — 生成结构化"学习小结"（含标题、定义、类比、盲点）
3. `store_summary` 节点 — 向量化小结，调用 MCP `store_knowledge`（chunk_type="summary"）
4. `update_knowledge_node` 节点 — 更新 PostgreSQL `knowledge_nodes` 表的 summary 字段

**验收标准**：
```python
result = summary_graph.invoke({
    "thread_id": "feynman-001",
    "messages": [...],  # 20 轮对话历史
    "topic": "量子纠缠",
    "user_id": "u1"
})
assert "teaching_note" in result
assert len(result["stored_vector_ids"]) > 0
```

---

#### T3.5 — 评估 Agent + BKT StateGraph

**文件**：`app/agents/eval_agent.py`

**工作内容**：

1. `load_references` 节点 — MCP `search_knowledge` 获取权威切片（top_k=10）
2. `score_factual` 节点 — CoT 评估事实准确性（JUDGE_MODEL）
3. `score_clarity` 节点 — CoT 评估表达精简度
4. `score_completeness` 节点 — CoT 评估系统完整度，对照知识图谱节点
5. `aggregate_score` 节点 — 加权计算综合分，调用 `bkt_service.update_bkt()`
6. `check_threshold` 条件边 — `p_lt < 0.75` → 触发复习；否则 → 掌握通知
7. `trigger_review` 节点 — 写入 `review_queue`，调用 MCP `send_feishu_card`
8. `update_knowledge_map` 节点 — 发布 Redis 事件通知前端刷新导图颜色

**验收标准**：
```python
result = eval_graph.invoke({
    "user_explanation": "量子纠缠就是两个粒子...",
    "knowledge_node_id": "node-001",
    "user_id": "u1"
})
assert 0.0 <= result["scores"]["factual"] <= 1.0
assert result["updated_bkt"]["p_lt"] != initial_p_lt
```

---

#### T3.6 — Celery 任务接入 Agent

**文件**：`app/workers/tasks.py`（实现原本的占位函数）

**工作内容**：
- `run_research_agent` → 调用 `research_graph.invoke()`，过程中发布 Redis progress 事件
- `run_feynman_turn` → 调用 `feynman_graph.invoke(Command(resume=user_message))`
- `process_feishu_action` → 根据 `action_value.type` 分发到对应 Graph

**验收标准**：
```bash
# 通过 API 触发，Celery Worker 日志显示 Agent 执行过程
curl -X POST /api/research/start -H "Authorization: Bearer $TOKEN" \
     -d '{"topic": "机器学习基础"}'
# → {"session_id": "...", "thread_id": "..."}
# Worker 日志出现：[research_agent] check_cold_start → generate_plan → ...
```

---

## Phase 4 — 前端基础工程

### 目标

完成登录认证、路由守卫、API Client 和状态管理基础，为功能页面开发铺路。

#### T4.1 — 认证流程

**文件**：`src/stores/authStore.ts`、`src/pages/LoginPage.tsx`、`src/lib/api-client.ts`

**工作内容**：
- `api-client.ts`：`fetchWithAuth()` 封装，自动注入 `Authorization` Header，401 时自动 refresh
- `authStore`（Zustand）：`user`、`accessToken`、`login()`、`logout()`、`refreshToken()`
- `LoginPage`：邮箱密码表单，提交后调用 `/auth/login`，成功跳转 `/app/dashboard`
- `ProtectedRoute` 组件：未登录时重定向到 `/login`

**验收标准**：
- 登录成功 → 跳转 Dashboard
- 直接访问 `/app/*` → 跳转 `/login`
- Access Token 过期 → 自动 refresh，请求无感重试
- Refresh Token 失效 → 跳转登录页

---

#### T4.2 — React Query 配置 + 全局错误处理

**文件**：`src/lib/query-client.ts`、`src/components/ErrorBoundary.tsx`

**工作内容**：
- 配置 `QueryClient`：staleTime 5 分钟、retry 2 次、全局 error handler
- `ErrorBoundary` 组件：捕获渲染错误，显示友好错误页
- Toast 通知组件（用于 API 错误提示）

---

#### T4.3 — AppShell 与导航

**文件**：`src/components/AppShell.tsx`、`src/pages/DashboardPage.tsx`

**工作内容**：
- 左侧导航栏（研究 / 费曼 / 知识导图 / 设置）
- Dashboard 首页（学习统计占位卡片）
- WebSocket Hook：`src/hooks/useWebSocket.ts`（连接 `/ws/{sessionId}`，自动重连）

---

## Phase 5 — 前端核心功能页面

#### T5.1 — 深度研究页面

**文件**：`src/pages/ResearchPage.tsx`、`src/components/research/`

**工作内容**：
- `TopicInput`：文本输入 + 提交按钮，调用 `POST /api/research/start`
- `ResearchProgress`：订阅 WebSocket，显示进度条和当前执行节点名
- `ResearchResult`：Markdown 渲染研究报告，"生成知识导图"按钮
- `researchStore`（Zustand）：管理会话状态

**验收标准**：
- 输入主题 → 进度条实时更新 → 报告渲染完成
- 刷新页面后历史会话列表可恢复（React Query 缓存）

---

#### T5.2 — 费曼对话页面

**文件**：`src/pages/FeynmanPage.tsx`、`src/components/feynman/`

**工作内容**：
- `VoiceInput` 组件：实现设计文档 §7.3 的分层语音策略
  - 默认：`window.SpeechRecognition`
  - 可选：`@huggingface/transformers` Whisper（Web Worker 内运行，避免阻塞主线程）
- `ChatBubbles`：区分 `student`/`teacher`/`user` 三种气泡样式
- `SessionControls`：结束会话按钮，调用 `POST /api/feynman/end`
- WebSocket 实时接收 Agent 回复（流式显示打字机效果）

**验收标准**：
- 语音输入正确转为文字
- 三种气泡样式视觉上清晰区分
- 发送消息后 Agent 回复在 3 秒内开始流式显示

---

#### T5.3 — 知识导图页面

**文件**：`src/pages/KnowledgeMapPage.tsx`、`src/components/knowledge/`

**工作内容**：
- 调用 `GET /api/knowledge/map` 获取 nodes/edges
- `transformToFlow()` 工具函数：
  - 树状结构 → Dagre 布局
  - 有环/复杂图 → ELK 布局
- `KnowledgeNode` 自定义节点：
  - 根据 `mastery`（P(L_t)）显示热力色（绿/黄/红）
  - `needs_review=true` 时显示红色警告角标
- `NodeSidebar` 抽屉：点击节点显示详情 + BKT 掌握度雷达图
- 工具栏：切换布局引擎、全屏、重置视图

**验收标准**：
- 导图正确渲染，节点可拖拽、缩放
- 点击节点抽屉正确显示 BKT 状态
- 复习提醒节点高亮显示

---

## Phase 6 — 飞书集成

#### T6.1 — 飞书 Webhook 端点

**文件**：`app/routers/webhooks.py`

**工作内容**：
- `POST /webhooks/feishu`：
  1. 验证 `X-Lark-Signature` 签名（防伪造）
  2. 处理飞书的 URL 验证 challenge 请求
  3. 解析 `card.action.trigger` 事件
  4. 立即 enqueue Celery 任务
  5. 返回 HTTP 200 + 卡片更新为"处理中"

**验收标准**：
```bash
# 使用飞书开放平台的消息模拟工具发送 callback
# 后端日志显示：收到回调 → 入队成功 → 返回 200
# 飞书侧卡片变为 Loading 状态
```

---

#### T6.2 — 飞书卡片模板

**文件**：`app/services/feishu_service.py`（补充卡片模板函数）

实现以下卡片 JSON 2.0 模板：

1. **复习提醒卡片**：显示知识点名称、当前掌握度、"启动复习"按钮
2. **研究完成通知卡片**：显示研究主题、摘要、"查看知识导图"链接
3. **通用加载卡片**：处理中的 Loading 状态

**验收标准**：
- 在飞书 App 中收到结构正确的卡片
- 点击按钮后卡片更新为加载状态，工作流完成后更新为结果

---

## Phase 7 — 集成联调与端到端测试

#### T7.1 — 完整学习流程端到端测试

**文件**：`tests/e2e/test_full_learning_flow.py`

测试场景（按依赖顺序）：

```mermaid
flowchart TD
    S1["1. 用户注册 + 登录"] --> S2["2. 触发深度研究\n主题：机器学习"]
    S2 --> S3["3. 轮询研究进度\n直到 status=completed"]
    S3 --> S4["4. 获取知识导图\n验证 nodes/edges 非空"]
    S4 --> S5["5. 启动费曼对话\n指定一个知识节点"]
    S5 --> S6["6. 模拟 3 轮对话\n发送解释 → 接收追问"]
    S6 --> S7["7. 结束会话\n触发总结 + 评估"]
    S7 --> S8["8. 查询 BKT 状态\n验证 p_lt 已更新"]
    S8 --> S9["9. 查询复习队列\n验证数据写入"]
```

---

#### T7.2 — 单元测试补全

**目标覆盖率**：核心模块（agents, services）≥ 80%

- `tests/unit/test_research_agent.py`：所有节点函数 Mock LLM 测试
- `tests/unit/test_feynman_agent.py`：interrupt/resume 流程测试
- `tests/unit/test_eval_agent.py`：CoT 评分 + BKT 更新测试
- `tests/unit/test_vector_service.py`：隔离验证测试

---

#### T7.3 — API 契约测试

**文件**：`tests/integration/test_api_contracts.py`

验证所有 API 端点的请求/响应 Schema 与 `schemas.py` 定义一致，防止接口漂移。

---

## Phase 8 — 可观测性与生产加固

#### T8.1 — LangSmith 追踪集成

**文件**：`app/core/tracing.py`

**工作内容**：
- 设置 `LANGSMITH_TRACING=true`、`LANGSMITH_PROJECT`
- 为每个 StateGraph 配置 `run_name` 和 `tags`（含 `user_id`、`session_type`）
- 在 LangSmith 控制台验证 Token 成本统计和节点延迟报告

**验收标准**：
- LangSmith UI 中可查看完整的 Research Agent 执行树
- 每个 LLM 调用显示 token_input、token_output、cost

---

#### T8.2 — 结构化日志

**文件**：`app/core/logging.py`

**工作内容**：
- 配置 `structlog`，输出 JSON Lines 格式
- 每个 StateGraph 节点入口/出口添加结构化日志（`run_id`、`node_name`、`latency_ms`、`token_total`）
- Celery 任务日志同步格式化

---

#### T8.3 — 错误处理加固

**文件**：所有 Agent 文件 + `app/workers/tasks.py`

**工作内容**：
- LLM 调用三级降级链（primary → fallback → local GGUF）
- Celery 任务指数退避重试（`retry_backoff=True`）
- Qdrant 写入幂等保障（`document_id` 去重）
- 死信队列（`DLQ`）：超过最大重试次数的任务写入 `dead_letter` Redis list，告警

---

#### T8.4 — 复习守护进程

**文件**：`app/workers/tasks.py`（新增定时任务）

**工作内容**：
- Celery Beat 定时任务，每小时扫描 `bkt_states` 表
- 找出 `p_lt < 0.75` 且未在 `review_queue` 中的记录
- 写入 `review_queue`，调用 MCP `send_feishu_card` 发送提醒

```python
@celery_app.task
def scan_and_schedule_reviews():
    users_to_review = bkt_service.check_needs_review_all_users()
    for user_id, node_id in users_to_review:
        review_queue_service.enqueue(user_id, node_id)
        feishu_mcp.send_review_reminder(user_id, node_id)
```

---

## 12. 任务依赖总图

```mermaid
graph TD
    T01["T0.1 Docker Compose"] --> T02["T0.2 后端骨架"]
    T01 --> T03["T0.3 前端骨架"]
    T01 --> T04["T0.4 DB 迁移"]

    T02 & T04 --> T11["T1.1 JWT 认证"]
    T02 & T04 --> T12["T1.2 Qdrant 服务"]
    T02 & T04 --> T13["T1.3 BKT 服务"]
    T02 --> T14["T1.4 Celery 基础"]
    T02 --> T15["T1.5 WebSocket"]

    T12 --> T21["T2.1 mcp-kb"]
    T02 --> T22["T2.2 mcp-search"]
    T02 --> T23["T2.3 mcp-feishu"]
    T21 & T22 & T23 --> T24["T2.4 MCP Client 封装"]

    T24 --> T31["T3.1 共享状态定义"]
    T31 --> T32["T3.2 研究 Agent"]
    T31 --> T33["T3.3 费曼 Agent"]
    T31 --> T34["T3.4 总结 Agent"]
    T31 & T13 --> T35["T3.5 评估 Agent + BKT"]
    T32 & T33 & T34 & T35 --> T36["T3.6 Celery 接入 Agent"]

    T03 --> T41["T4.1 前端认证"]
    T03 --> T42["T4.2 React Query"]
    T41 & T42 --> T43["T4.3 AppShell"]

    T43 & T15 --> T51["T5.1 研究页面"]
    T43 --> T52["T5.2 费曼页面"]
    T43 --> T53["T5.3 知识导图"]

    T36 & T23 --> T61["T6.1 飞书 Webhook"]
    T61 --> T62["T6.2 飞书卡片模板"]

    T36 & T51 & T52 & T53 --> T71["T7.1 E2E 测试"]
    T71 --> T72["T7.2 单元测试补全"]
    T71 --> T73["T7.3 API 契约测试"]

    T72 & T73 --> T81["T8.1 LangSmith"]
    T72 & T73 --> T82["T8.2 结构化日志"]
    T72 & T73 --> T83["T8.3 错误处理加固"]
    T83 --> T84["T8.4 复习守护进程"]
```

---

## 13. 风险登记册

| 风险 | 影响 | 概率 | 缓解措施 |
|------|------|------|----------|
| LangGraph `interrupt()` Human-in-the-loop 与 Celery 任务生命周期不兼容 | 高 | 中 | 提前在 Spike 中验证；备选方案：用 Redis 存储对话状态替代 LangGraph checkpoint |
| Qdrant v1.17 RocksDB → Gridstore 迁移导致数据不可用 | 高 | 低 | 固定镜像版本；从 v1.16 升级时严格按官方升级路径 |
| 飞书 Open API 沙箱与正式环境行为差异 | 中 | 中 | 所有飞书功能均在沙箱完整验证后再切正式环境；保留非飞书通知降级 |
| 浏览器 Web Speech API 在某些浏览器不可用（Firefox 默认禁用） | 中 | 高 | 实现降级到 Faster-Whisper 云端的自动切换；前端显示兼容性提示 |
| LLM API 调用成本超出预算（深度研究 Agent 多跳） | 中 | 中 | 设置每次工作流 Token 预算上限（50k tokens）；Planner 节点优先使用 gpt-4o-mini |
| MCP stdio transport 在高并发下子进程数量爆炸 | 高 | 低 | Celery Worker 启动时初始化固定数量 MCP 子进程池；设置 Worker concurrency 上限 |
| Whisper Web Worker 内存占用导致低端设备崩溃 | 中 | 中 | 客户端 Whisper 默认关闭；开启时显示明确资源警告；提供即时退出选项 |

---

*实施过程中如遇架构调整，请同步更新本文档对应任务的验收标准与依赖关系。*
