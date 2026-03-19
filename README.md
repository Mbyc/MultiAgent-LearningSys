# 多智能体辅助学习系统

一个围绕“研究 -> 知识图谱 -> 费曼讲解 -> 评估与复习”闭环构建的全栈学习系统。项目提供：

- 主题研究：输入一个学习主题，系统自动拆解研究计划、检索资料、生成研究报告。
- 知识沉淀：把研究结果沉淀为知识节点，并写入向量库，支持后续检索与复用。
- 费曼练习：围绕知识节点进行多轮讲解对话，帮助用户暴露理解盲区。
- 学习评估：基于 BKT（Bayesian Knowledge Tracing）维护每个知识点的掌握度。
- 复习提醒：低掌握度节点进入复习队列，可通过飞书卡片触发回顾。

后端基于 `FastAPI + LangGraph + Celery + PostgreSQL + Redis + Qdrant`，前端基于 `React 19 + Vite + Zustand + TanStack Query + React Flow`。

## 系统架构

```mermaid
flowchart LR
    U[Browser / React] --> N[Nginx]
    N --> F[FastAPI]
    F --> PG[(PostgreSQL)]
    F --> RD[(Redis)]
    F --> QD[(Qdrant)]
    F --> C[Celery Worker / Beat]
    C --> G[LangGraph Agents]
    G --> MCP[MCP Servers<br/>Search / KB / Feishu]
```

```mermaid
sequenceDiagram
    participant User as 用户
    participant FE as Frontend
    participant API as FastAPI
    participant Worker as Celery Worker
    participant Store as Postgres/Redis/Qdrant

    User->>FE: 输入研究主题
    FE->>API: POST /api/research/start
    API->>Store: 创建 learning_session
    API->>Worker: 投递 run_research_agent
    Worker->>Store: 写入进度、研究报告、知识节点、BKT 状态
    Worker-->>FE: WebSocket 推送进度
    FE->>API: GET /api/research/{session_id}/report
    FE->>API: GET /api/knowledge/map
    User->>FE: 发起费曼讲解
    FE->>API: POST /api/feynman/start|message|end
    API->>Store: 更新总结、评估结果、复习队列
```

## 目录结构

```text
.
├─ backend/               # FastAPI、LangGraph、Celery、Alembic、测试
├─ frontend/              # React + Vite 前端
├─ infra/                 # Docker Compose、Nginx、镜像构建文件
└─ specs/                 # 需求、设计和实现规划文档
```

## 环境要求

- Docker Desktop / Docker Engine + Docker Compose
- Python `3.12`
- `uv`
- Node.js `22` 与 npm
- 一个兼容 OpenAI API 的模型服务密钥，或可在运行时通过请求头动态传入

## 环境变量

### Docker 模式

建议在 `infra/.env` 中放置运行 Docker Compose 所需变量，然后显式传给 `docker compose --env-file`。

最小示例：

```dotenv
PG_PASSWORD=postgres
JWT_SECRET=replace-with-a-long-random-secret

OPENAI_API_KEY=sk-xxxx
OPENAI_API_BASE=https://api.openai.com/v1

API_BASE_URL=http://localhost
FRONTEND_BASE_URL=http://localhost

LANGSMITH_TRACING=false
LANGSMITH_API_KEY=
TAVILY_API_KEY=

FEISHU_APP_ID=
FEISHU_APP_SECRET=
FEISHU_VERIFY_TOKEN=

PLANNER_MODEL=gpt-4o
SEARCHER_MODEL=gpt-4o-mini
RESEARCHER_MODEL=gpt-4o-mini
TEACHER_MODEL=gpt-4o
JUDGE_MODEL=gpt-4o
EMBEDDING_MODEL=text-embedding-3-small
```

关键变量说明：

| 变量 | 作用 | 是否必填 |
| --- | --- | --- |
| `PG_PASSWORD` | PostgreSQL 超级用户密码 | 是 |
| `JWT_SECRET` | JWT 签名密钥 | 是 |
| `OPENAI_API_KEY` | 后端默认模型密钥 | 建议填写 |
| `OPENAI_API_BASE` | OpenAI 兼容接口地址 | 否 |
| `TAVILY_API_KEY` | Web 搜索能力所需密钥 | 否 |
| `FEISHU_*` | 飞书通知与卡片回调 | 仅启用飞书时需要 |
| `LANGSMITH_*` | LangSmith 可观测性 | 可选 |

### 本地开发模式

后端会从 `backend/.env` 读取配置。一个可工作的本地示例：

```dotenv
APP_ENV=development
API_BASE_URL=http://localhost:8000
FRONTEND_BASE_URL=http://localhost:5173
ALLOWED_ORIGINS=["http://localhost:5173","http://localhost:3000"]

DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/ai_learning
REDIS_URL=redis://localhost:6379/0
QDRANT_URL=http://localhost:6333

JWT_SECRET=replace-with-a-long-random-secret
JWT_ALGORITHM=HS256

OPENAI_API_KEY=sk-xxxx
OPENAI_API_BASE=https://api.openai.com/v1

PLANNER_MODEL=gpt-4o
SEARCHER_MODEL=gpt-4o-mini
RESEARCHER_MODEL=gpt-4o-mini
TEACHER_MODEL=gpt-4o
JUDGE_MODEL=gpt-4o
EMBEDDING_MODEL=text-embedding-3-small

FEISHU_APP_ID=
FEISHU_APP_SECRET=
FEISHU_VERIFY_TOKEN=
TAVILY_API_KEY=
LANGSMITH_API_KEY=
LANGSMITH_TRACING=false
```

说明：

- 本地前端走 Vite 代理，默认不必额外配置 `VITE_API_BASE_URL`。
- 如果你不想使用代理，可在 `frontend/.env.local` 中显式设置 `VITE_API_BASE_URL=http://localhost:8000`。
- 如果不在环境变量中提供模型密钥，也可以在请求时通过 `X-LLM-*` 请求头动态覆盖。

## 运行方式

### 方式一：使用 Docker Compose

1. 准备环境变量文件 `infra/.env`。
2. 启动所有服务：

```bash
docker compose --env-file infra/.env -f infra/docker-compose.yml up -d --build
```

3. 执行数据库迁移：

```bash
docker compose --env-file infra/.env -f infra/docker-compose.yml exec fastapi alembic upgrade head
```

4. 打开服务：

- 应用首页：`http://localhost/`
- OpenAPI 文档：`http://localhost/docs`
- 健康检查：`http://localhost/health`

补充说明：

- Docker 模式下对外暴露的是 `nginx:80`，它会把 `/auth`、`/api`、`/webhooks`、`/ws` 代理到 FastAPI。
- `celery-worker` 负责研究、费曼和飞书异步任务，`celery-beat` 负责定时扫描复习队列。

### 方式二：本地分服务开发

先只拉起基础依赖：

```bash
docker compose --env-file infra/.env -f infra/docker-compose.yml up -d postgres redis qdrant
```

启动后端：

```bash
cd backend
uv sync --extra dev
uv run alembic upgrade head
uv run fastapi dev app/main.py --host 0.0.0.0 --port 8000
```

启动 Celery Worker：

```bash
cd backend
uv run celery -A app.workers.celery_app worker --loglevel=info -c 4 -Q default,research,feynman
```

启动 Celery Beat：

```bash
cd backend
uv run celery -A app.workers.celery_app beat --loglevel=info
```

启动前端：

```bash
cd frontend
npm install
npm run dev
```

本地访问地址：

- 前端：`http://localhost:5173`
- 后端文档：`http://localhost:8000/docs`

## 常用开发命令

后端测试：

```bash
cd backend
uv run pytest
```

前端构建：

```bash
cd frontend
npm run build
```

## 核心 API 请求示例

下面示例默认直接访问本地 FastAPI：`BASE_URL=http://localhost:8000`。如果你走 Docker + Nginx 统一入口，请把 `BASE_URL` 改成 `http://localhost`。

先准备几个变量：

```bash
BASE_URL=http://localhost:8000
ACCESS_TOKEN=<你的 access_token>
REFRESH_TOKEN=<你的 refresh_token>
SESSION_ID=<研究返回的 session_id>
NODE_ID=<知识图谱中的 knowledge_node_id>
THREAD_ID=<费曼会话 thread_id>
OPENAI_API_KEY=<可选，若后端未配置默认模型密钥时使用>
```

### 1. 注册

```bash
curl -X POST "$BASE_URL/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "demo@example.com",
    "password": "passw0rd123"
  }'
```

### 2. 登录

```bash
curl -X POST "$BASE_URL/auth/login" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "demo@example.com",
    "password": "passw0rd123"
  }'
```

### 3. 刷新令牌

```bash
curl -X POST "$BASE_URL/auth/refresh" \
  -H "Content-Type: application/json" \
  -d "{
    \"refresh_token\": \"$REFRESH_TOKEN\"
  }"
```

### 4. 测试运行时 LLM 配置

如果你没有在服务端环境变量中设置默认模型配置，可以按请求动态传入：

```bash
curl -X POST "$BASE_URL/api/settings/test-llm" \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H "X-LLM-Api-Key: $OPENAI_API_KEY" \
  -H "X-LLM-Base-Url: https://api.openai.com/v1"
```

支持的运行时请求头：

- `X-LLM-Api-Key`
- `X-LLM-Base-Url`
- `X-LLM-Planner-Model`
- `X-LLM-Searcher-Model`
- `X-LLM-Researcher-Model`
- `X-LLM-Teacher-Model`
- `X-LLM-Judge-Model`

### 5. 发起研究

```bash
curl -X POST "$BASE_URL/api/research/start" \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "topic": "Transformer"
  }'
```

### 6. 查询研究进度

```bash
curl -X GET "$BASE_URL/api/research/$SESSION_ID/status" \
  -H "Authorization: Bearer $ACCESS_TOKEN"
```

### 7. 获取研究报告

```bash
curl -X GET "$BASE_URL/api/research/$SESSION_ID/report" \
  -H "Authorization: Bearer $ACCESS_TOKEN"
```

### 8. 获取知识图谱

```bash
curl -X GET "$BASE_URL/api/knowledge/map" \
  -H "Authorization: Bearer $ACCESS_TOKEN"
```

### 9. 获取知识节点详情

```bash
curl -X GET "$BASE_URL/api/knowledge/nodes/$NODE_ID" \
  -H "Authorization: Bearer $ACCESS_TOKEN"
```

### 10. 启动费曼会话

```bash
curl -X POST "$BASE_URL/api/feynman/start" \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \"knowledge_node_id\": \"$NODE_ID\"
  }"
```

### 11. 发送一轮费曼解释

```bash
curl -X POST "$BASE_URL/api/feynman/message" \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \"thread_id\": \"$THREAD_ID\",
    \"content\": \"Transformer 通过自注意力机制建模序列中任意位置之间的关系。\"
  }"
```

### 12. 结束费曼会话并触发总结与评估

```bash
curl -X POST "$BASE_URL/api/feynman/end" \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \"thread_id\": \"$THREAD_ID\"
  }"
```

### 13. 查看知识点掌握度

```bash
curl -X GET "$BASE_URL/api/eval/bkt/$NODE_ID" \
  -H "Authorization: Bearer $ACCESS_TOKEN"
```

## 设计与实现手记

### 1. 技术选型

#### 为什么选择 FastAPI

我选择 `FastAPI`，主要是因为这个项目并不是一个简单的 CRUD 应用，而是一个带有长链路异步任务、运行时模型配置、WebSocket 进度流和较强类型约束的 AI 工作流系统。FastAPI 在这些方面比较合适：

- 原生异步：研究、向量检索、Redis、Webhook、WebSocket 都是 I/O 密集型操作，异步模型更自然。
- 类型驱动：Pydantic 模型直接定义请求和响应契约，减少前后端联调歧义。
- 依赖注入清晰：鉴权、数据库会话、运行时 LLM 配置都可以独立注入。
- OpenAPI 自动生成：对调试、联调和后续接入第三方客户端都很有价值。

对这个项目来说，FastAPI 不是为了“快写一个接口”，而是为了把“强约束的工作流 API”和“异步 Agent 编排”放在同一个清晰的边界内。

#### 为什么选择 LangGraph

研究和费曼对话都不是单次 prompt 能稳定解决的问题。相比纯 prompt chaining，我更倾向于把流程建成显式状态图：

- 节点职责明确：例如 `generate_plan`、`search_gap_fill`、`synthesize_node`、`teacher_intervene`。
- 条件分支可控：比如是否冷启动、是否需要继续追问、何时进入总结。
- 易于恢复和观测：长链路任务比普通 API 更需要检查点和可追踪状态。

这也是为什么项目的核心不是“调用几个模型接口”，而是“把推理过程工程化”。

#### 为什么这样设计数据库表

当前数据库是围绕学习闭环拆成 6 张核心表：

- `users`：账号与身份信息。
- `learning_sessions`：一次研究任务的生命周期，保存主题、状态、最终报告。
- `knowledge_nodes`：研究沉淀后的知识节点，`parent_id` 表示层级关系，`metadata(JSONB)` 存放研究摘要、计划节点 ID、依赖信息等半结构化数据。
- `bkt_states`：把知识掌握度独立成热更新表，避免每次评估都去改动大对象。
- `review_queue`：把“需要复习”显式建模，便于定时扫描与外部通知。
- `feishu_tokens`：用于飞书卡片回调防重放和一次性消费。

这个建模方式背后的取舍是：

- 结构化部分放 PostgreSQL，保证一致性和事务能力。
- 变化快、字段不完全固定的研究元数据放 `JSONB`，避免为了实验性字段频繁迁移表结构。
- 语义检索内容不强塞进关系表，而是进入 Qdrant，职责清晰。

#### 为什么 API 设计成“工作流型”而不是“纯 CRUD”

我没有把研究和费曼强行设计成一堆通用资源接口，而是保留了更贴近业务的动作型 API：

- `POST /api/research/start`
- `GET /api/research/{session_id}/status`
- `GET /api/research/{session_id}/report`
- `POST /api/feynman/start`
- `POST /api/feynman/message`
- `POST /api/feynman/end`

这样设计的原因很直接：这些动作天然是有状态、有阶段、有副作用的工作流。如果伪装成通用 CRUD，接口表面上会“更 REST”，但实际调用方会更难理解系统边界。

### 2. 核心实现

#### 难点一：Agent 的决策逻辑如何做得可控

这部分的核心做法不是把所有决策都交给模型，而是把“流程控制权”尽量收回到代码中。

研究流程中，我把任务拆成：

1. 冷启动检查
2. 研究计划生成
3. 节点级检索
4. 节点级摘要
5. 总报告整合
6. 向量库存储
7. 进度通知

也就是说，LLM 负责生成内容，但“下一步做什么”主要由状态机控制。这种方式的优势是失败模式清晰，方便补偿和追踪。

费曼流程中，关键点是 `interrupt/resume` 的人机协同：

- `student_agent` 负责提出更像学生视角的问题。
- 用户给出解释后，系统不会立刻盲信，而是先经过 `_needs_extra_help(...)` 这一层轻量判定。
- 判定逻辑综合了不确定性词、解释长度、主题关键词命中率等启发式规则。
- 只有在需要时，`teacher_agent` 才进入更强的纠偏模式。

这样做的目的不是完全替代模型判断，而是给模型输出加一层可预期的护栏，避免会话过早跑偏或变成无效夸奖。

#### 难点二：异步任务与实时进度怎么兼顾

研究任务可能持续几十秒甚至更久，所以接口层和执行层必须拆开：

- FastAPI 负责受理请求，立即返回 `session_id/thread_id`。
- Celery 负责执行耗时工作流。
- Redis 用于存状态和发布进度事件。
- WebSocket 把 `progress:{session_id}` 频道里的事件推给前端。

这里还有一个工程细节：如果 Celery broker 暂时不可用，代码会回退到 FastAPI `BackgroundTasks` 执行。这不是为了追求完美的高可用，而是为了让本地开发和弱依赖环境也能跑通主流程。

#### 难点三：知识图谱详情页的性能问题

这个项目里另一个实际踩过的坑是知识节点详情。研究摘要可能很长，如果在图谱页直接渲染完整 Markdown，很容易把前端主线程拖死，交互表现会非常差。

所以我把详情读取拆成了两层：

- `/api/knowledge/nodes/{node_id}`：返回轻量预览，摘要会被裁剪，元数据也只保留可展示的部分。
- `/api/knowledge/nodes/{node_id}/full`：只有真正需要时才返回完整内容。

这个改动的价值不在“接口多了一个”，而在于它把内容量和交互流畅度解耦了。对知识图谱这种页面来说，这比单纯优化渲染器更有效。

#### 难点四：层级知识节点的删除一致性

知识节点存在父子层级，删除根节点时，子节点、对应的 BKT 状态和复习队列都必须一起清掉。这里我采用的是应用层 DFS 收集后代，再批量删除关联数据，而不是直接依赖数据库递归查询。

这样做的原因是：

- 当前节点树规模可控，应用层遍历足够简单直接。
- 能同时把 `review_queue` 和 `bkt_states` 的清理逻辑收在一个事务边界里。
- 避免过早引入数据库方言相关的递归 CTE 复杂度。

### 3. 权衡与展望

#### 当前实现的局限性

目前版本已经能跑通完整学习闭环，但还有几个明显限制：

- `knowledge_nodes` 只有一个 `parent_id`，更像树，而不是真正的多父依赖 DAG。
- 研究节点当前基本按顺序执行，还没有做更激进的并行调度。
- Redis 的内存回退实现更适合本地开发，不适合多实例生产环境。
- 向量库存储的内容仍偏“报告级摘要”，更细粒度的 chunk 策略还有提升空间。
- 缺少严格的租户隔离、限流、配额和任务优先级策略。

#### 如果未来要支撑百万级用户，我会怎么调整

如果目标变成百万级用户，当前架构需要从“单体工作流系统”升级为“可横向扩展的任务平台”：

- 把 API 层、工作流执行层、通知层拆得更彻底，按队列和职责分别扩容。
- Redis 只做缓存和短状态，长链路事件流迁移到 Kafka 或 Redis Streams。
- PostgreSQL 做分区、读写分离和更明确的冷热数据分层。
- Qdrant 使用集群部署，并把 embedding、切片、索引构建异步化。
- WebSocket 独立为网关服务，避免 API 实例同时承担太多长连接。
- 研究任务引入任务优先级、配额和租户级隔离，防止单用户占满 Worker。
- 报告正文、原始检索结果、长文本总结转存对象存储，数据库里只保留索引与元数据。
- 更完整的可观测性：LangSmith / OpenTelemetry / 结构化日志 / 死信队列监控全部常态化。

换句话说，当前实现更像“产品正确性优先”的架构；如果进入大规模阶段，重点会从“能不能完成闭环”转向“吞吐、隔离、成本和故障域控制”。

## 备注

- OpenAPI 文档是了解接口最直接的方式：`/docs`
- 飞书集成是可选能力；未配置 `FEISHU_*` 时，主学习闭环仍可独立运行
- 后端测试已经覆盖认证、研究、费曼、BKT、飞书回调、复习扫描与知识节点删除等核心契约
