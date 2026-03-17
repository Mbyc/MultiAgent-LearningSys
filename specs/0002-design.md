# 模块化多智能体辅助学习系统 — 详细设计文档

> 文档编号：0002-design
> 基准规格：[0001-spec.md](./0001-spec.md)
> 编写日期：2026-03-16
> 状态：草稿 v1.0

---

## 目录

1. [文档目标与范围](#1-文档目标与范围)
2. [技术栈版本清单](#2-技术栈版本清单)
3. [系统整体架构](#3-系统整体架构)
4. [项目目录结构](#4-项目目录结构)
5. [后端服务详细设计](#5-后端服务详细设计)
6. [MCP 服务层设计](#6-mcp-服务层设计)
7. [前端工程详细设计](#7-前端工程详细设计)
8. [Agent 工作流详细设计](#8-agent-工作流详细设计)
9. [数据库与持久化设计](#9-数据库与持久化设计)
10. [安全与认证设计](#10-安全与认证设计)
11. [API 接口设计](#11-api-接口设计)
12. [部署架构设计](#12-部署架构设计)
13. [可观测性设计](#13-可观测性设计)
14. [错误处理与降级策略](#14-错误处理与降级策略)

---

## 1. 文档目标与范围

本文档在规格文档（0001-spec.md）的基础上，给出可直接指导工程实现的**详细技术设计**，涵盖：

- 每一层的模块划分、接口定义与数据契约
- LangGraph 状态机的完整节点/边定义
- 数据库 Schema（PostgreSQL + Qdrant）
- Docker Compose 部署拓扑
- 前端组件树与状态管理方案

本文档**不涉及**：具体提示词（Prompt）内容、UI 视觉稿、业务运营规则。

---

## 2. 技术栈版本清单

### 2.1 后端

| 包名 | 版本 | 用途 |
|------|------|------|
| Python | 3.12 | 运行时 |
| `fastapi[standard]` | ^0.135.0 | HTTP 框架 |
| `langgraph` | ^1.1.0 | Agent 状态图编排 |
| `langchain` | ^0.3.x | LLM 工具链基础 |
| `langchain-openai` | ^0.3.x | OpenAI 适配器 |
| `langchain-community` | ^0.3.x | 工具集成 |
| `mcp` | ^1.26.0 | MCP 协议 Python SDK |
| `qdrant-client` | ^1.13.x | 向量数据库客户端 |
| `sqlalchemy` | ^2.0 | ORM |
| `alembic` | ^1.14 | 数据库迁移 |
| `asyncpg` | ^0.30 | PostgreSQL 异步驱动 |
| `PyJWT` | ^2.10 | JWT 认证 |
| `celery` | ^5.4 | 异步任务队列 |
| `redis` | ^5.2 | 任务队列 Broker / 语义缓存 |
| `langsmith` | ^0.3.x | LLM 追踪与评估 |
| `opentelemetry-sdk` | ^1.30 | 可观测性 |
| `pydantic` | ^2.10 | 数据验证 |
| `sentence-transformers` | ^3.4 | 本地 Embedding |
| `faster-whisper` | ^1.1 | 云端语音转录（可选容器）|

### 2.2 前端

| 包名 | 版本 | 用途 |
|------|------|------|
| React | ^19.0 | UI 框架 |
| TypeScript | ^5.7 | 类型系统 |
| `@xyflow/react` | ^12.10.1 | 知识导图渲染 |
| `@huggingface/transformers` | ^3.x | 浏览器端 Whisper (可选) |
| `zustand` | ^5.0 | 客户端状态管理 |
| `tanstack/react-query` | ^5.x | 服务端状态 & 缓存 |
| `@dagrejs/dagre` | ^1.1 | 树状布局引擎 |
| `elkjs` | ^0.9 | 复杂图布局引擎 |
| Vite | ^6.x | 构建工具 |
| Tailwind CSS | ^4.x | 原子 CSS |

### 2.3 基础设施

| 组件 | 版本 | 说明 |
|------|------|------|
| Docker | 27.x | 容器运行时 |
| Docker Compose | 2.x | 多服务编排 |
| Qdrant | ^1.17 | 向量数据库服务 |
| PostgreSQL | 17 | 关系型数据库 |
| Redis | 7.4 | 缓存 & 消息队列 |
| Nginx | 1.27 | 反向代理 |
| MinIO | RELEASE.2025 | 本地对象存储（可选）|

---

## 3. 系统整体架构

### 3.1 分层架构总览

```mermaid
graph TB
    subgraph 客户端层
        Browser["浏览器\nReact 19 SPA"]
        FeishuApp["飞书客户端\n消息卡片"]
    end

    subgraph 接入层
        Nginx["Nginx 反向代理\n:80 / :443"]
    end

    subgraph 应用服务层
        FastAPI["FastAPI\n:8000\nJWT 中间件"]
        Celery["Celery Worker\n异步任务执行"]
        Redis["Redis 7\nBroker + 语义缓存"]
    end

    subgraph Agent 编排层
        LangGraph["LangGraph 1.1\n状态图引擎"]
        ResearchSG["深度研究\nStateGraph"]
        FeynmanSG["费曼对话\nStateGraph"]
        SummarySG["总结入库\nStateGraph"]
        EvalSG["评估 BKT\nStateGraph"]
    end

    subgraph MCP 服务层
        MCPGateway["MCP Gateway\n工具路由"]
        KBServer["知识库 Server\nmcp-kb"]
        SearchServer["搜索 Server\nmcp-search"]
        FeishuServer["飞书 Server\nmcp-feishu"]
    end

    subgraph 数据持久层
        Qdrant["Qdrant :6333\n向量数据库"]
        PG["PostgreSQL :5432\n关系型数据库"]
    end

    subgraph 外部服务
        LLM["LLM API\nOpenAI / Anthropic"]
        FeishuOpenAPI["飞书开放平台\nWebhook / Card API"]
        WebSearch["搜索引擎 API\nTavily / SerpAPI"]
    end

    Browser -->|"REST / WebSocket"| Nginx
    FeishuApp -->|"Card Callback POST"| Nginx
    Nginx --> FastAPI
    FastAPI -->|"enqueue task"| Redis
    Redis --> Celery
    Celery --> LangGraph
    LangGraph --> ResearchSG
    LangGraph --> FeynmanSG
    LangGraph --> SummarySG
    LangGraph --> EvalSG
    ResearchSG & FeynmanSG & SummarySG & EvalSG -->|"MCP tool call"| MCPGateway
    MCPGateway --> KBServer
    MCPGateway --> SearchServer
    MCPGateway --> FeishuServer
    KBServer --> Qdrant
    FastAPI --> PG
    LangGraph -->|"LLM 推理"| LLM
    FeishuServer --> FeishuOpenAPI
    SearchServer --> WebSearch
    FastAPI -->|"LangSmith trace"| LangSmith["LangSmith\n可观测性"]
```

### 3.2 请求流向说明

| 场景 | 路径 |
|------|------|
| 普通同步请求（登录、查询状态） | Browser → Nginx → FastAPI → PG/Qdrant → 响应 |
| 触发 Agent 工作流 | Browser → FastAPI → Redis → Celery → LangGraph → MCP → LLM |
| WebSocket 实时推送 | FastAPI WebSocket → Browser（流式进度/对话） |
| 飞书卡片回调 | FeishuApp → Nginx → FastAPI → Redis（立即 200）→ Celery（延迟更新卡片） |

---

## 4. 项目目录结构

```mermaid
graph LR
    Root["项目根目录"]
    Root --> BE["backend/"]
    Root --> FE["frontend/"]
    Root --> INFRA["infra/"]
    Root --> Specs["specs/"]

    BE --> AppDir["app/"]
    AppDir --> Main["main.py\nFastAPI 入口"]
    AppDir --> Routers["routers/\nAPI 路由"]
    AppDir --> Agents["agents/\nLangGraph Agents"]
    AppDir --> MCP["mcp_servers/\nMCP Server 实现"]
    AppDir --> Models["models/\nORM + Pydantic"]
    AppDir --> Services["services/\n业务逻辑"]
    AppDir --> Core["core/\n配置/安全/依赖"]
    AppDir --> Workers["workers/\nCelery 任务"]
    BE --> Tests["tests/\n单元/集成测试"]
    BE --> Alembic["alembic/\n数据库迁移"]

    FE --> Src["src/"]
    Src --> Pages["pages/\n页面组件"]
    Src --> Components["components/\n通用组件"]
    Src --> Hooks["hooks/\n自定义 Hook"]
    Src --> Stores["stores/\nZustand Store"]
    Src --> Workers2["workers/\nWeb Worker"]
    Src --> Lib["lib/\nAPI Client"]

    INFRA --> DC["docker-compose.yml"]
    INFRA --> DockerFiles["dockerfiles/"]
    INFRA --> Nginx2["nginx/"]
```

### 4.1 后端目录详解

```
backend/
├── app/
│   ├── main.py                    # FastAPI 应用工厂，挂载路由、中间件
│   ├── routers/
│   │   ├── auth.py                # POST /auth/login, /auth/refresh
│   │   ├── research.py            # POST /research/start, GET /research/{id}
│   │   ├── feynman.py             # POST /feynman/start, /feynman/message
│   │   ├── knowledge.py           # GET /knowledge/map, /knowledge/nodes
│   │   ├── evaluation.py          # GET /eval/bkt/{node_id}
│   │   └── webhooks.py            # POST /webhooks/feishu
│   ├── agents/
│   │   ├── research_agent.py      # 深度研究 StateGraph 定义
│   │   ├── feynman_agent.py       # 费曼对话 StateGraph 定义
│   │   ├── summary_agent.py       # 总结入库 StateGraph 定义
│   │   ├── eval_agent.py          # 评估 + BKT StateGraph 定义
│   │   └── shared_state.py        # 共享 TypedDict 状态定义
│   ├── mcp_servers/
│   │   ├── kb_server.py           # 知识库 MCP Server
│   │   ├── search_server.py       # 搜索 MCP Server
│   │   └── feishu_server.py       # 飞书 MCP Server
│   ├── models/
│   │   ├── orm.py                 # SQLAlchemy ORM 表定义
│   │   └── schemas.py             # Pydantic 请求/响应模型
│   ├── services/
│   │   ├── vector_service.py      # Qdrant 封装（读写/隔离）
│   │   ├── bkt_service.py         # BKT 概率更新逻辑
│   │   ├── feishu_service.py      # 飞书卡片构建与推送
│   │   └── auth_service.py        # JWT 生成/校验
│   ├── core/
│   │   ├── config.py              # 环境变量 Pydantic Settings
│   │   ├── security.py            # JWT 工具函数
│   │   ├── database.py            # AsyncEngine + Session 工厂
│   │   └── dependencies.py        # FastAPI Depends 注入
│   └── workers/
│       ├── celery_app.py          # Celery 应用配置
│       └── tasks.py               # Celery 任务（触发各 Agent）
├── tests/
│   ├── unit/                      # 单元测试（Mock LLM）
│   └── integration/               # 集成测试（真实 StateGraph）
└── alembic/
    └── versions/                  # 数据库迁移脚本
```

---

## 5. 后端服务详细设计

### 5.1 FastAPI 应用结构

```mermaid
graph TD
    App["FastAPI App\nmain.py"]
    App --> MW1["CORS 中间件"]
    App --> MW2["JWT 认证中间件\n/api/* 路由保护"]
    App --> MW3["OTel 追踪中间件"]
    App --> MW4["请求日志中间件"]

    App --> R1["router: /auth"]
    App --> R2["router: /api/research"]
    App --> R3["router: /api/feynman"]
    App --> R4["router: /api/knowledge"]
    App --> R5["router: /api/eval"]
    App --> R6["router: /webhooks"]
    App --> WS["WebSocket: /ws/{session_id}"]

    R2 -->|"enqueue"| CeleryTask["Celery Task\nrun_research_agent()"]
    R3 -->|"enqueue"| CeleryTask2["Celery Task\nrun_feynman_turn()"]
    R6 -->|"立即 200 + enqueue"| CeleryTask3["Celery Task\nprocess_feishu_action()"]
    WS -->|"subscribe Redis pub/sub"| ProgressPush["实时进度推送"]
```

### 5.2 LangGraph Checkpoint 配置

所有 StateGraph 共用基于 Redis 的 Checkpointer，实现持久化断点恢复：

```python
# app/core/checkpointer.py
from langgraph.checkpoint.redis import RedisSaver

def get_checkpointer() -> RedisSaver:
    return RedisSaver.from_conn_string(settings.REDIS_URL)
```

每次调用 Agent 时传入 `thread_id`：
```python
config = {"configurable": {"thread_id": f"{user_id}_{session_type}_{ts}"}}
graph.invoke(input_state, config=config)
```

### 5.3 Celery 任务设计

```python
# workers/tasks.py
@celery_app.task(bind=True, max_retries=3, default_retry_delay=5)
def run_research_agent(self, user_id: str, topic: str, session_id: str):
    """触发深度研究 Agent，完成后通过 Redis pub/sub 通知前端"""
    ...

@celery_app.task(bind=True, acks_late=True)
def run_feynman_turn(self, thread_id: str, user_message: str, user_id: str):
    """执行费曼对话单轮，流式输出通过 WebSocket 推送"""
    ...

@celery_app.task(bind=True)
def process_feishu_action(self, action_value: dict, token: str, user_id: str):
    """处理飞书卡片操作，完成后更新卡片"""
    ...
```

---

## 6. MCP 服务层设计

### 6.1 MCP Server 拓扑

```mermaid
graph LR
    subgraph LangGraph Agents
        RA["研究 Agent"]
        FA["费曼 Agent"]
        SA["总结 Agent"]
        EA["评估 Agent"]
    end

    subgraph MCP Gateway
        GW["MCPClient\n统一工具调用入口"]
    end

    subgraph MCP Servers
        KB["mcp-kb\nstdio transport\n知识库工具"]
        SR["mcp-search\nstdio transport\n搜索工具"]
        FS["mcp-feishu\nstdio transport\n飞书工具"]
    end

    subgraph 底层服务
        Qdrant["Qdrant"]
        Tavily["Tavily API"]
        FeishuAPI["飞书 Open API"]
    end

    RA & FA & SA & EA --> GW
    GW --> KB & SR & FS
    KB --> Qdrant
    SR --> Tavily
    FS --> FeishuAPI
```

### 6.2 知识库 MCP Server 工具定义

```python
# mcp_servers/kb_server.py
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("knowledge-base")

@mcp.tool()
async def search_knowledge(
    query: str,
    user_id: str,
    top_k: int = 5,
    include_public: bool = True
) -> list[dict]:
    """在用户私有知识库（及公共知识库）中执行语义搜索"""
    ...

@mcp.tool()
async def store_knowledge(
    content: str,
    user_id: str,
    metadata: dict,
    document_id: str
) -> str:
    """将文本内容向量化后写入用户知识库，返回向量 ID"""
    ...

@mcp.tool()
async def check_knowledge_empty(user_id: str) -> bool:
    """检查用户知识库是否为空（冷启动检测）"""
    ...
```

### 6.3 搜索 MCP Server 工具定义

```python
@mcp.tool()
async def web_search(query: str, num_results: int = 10) -> list[dict]:
    """调用 Tavily Search API 执行网络搜索，返回标题+摘要+URL"""
    ...

@mcp.tool()
async def fetch_and_parse(url: str) -> str:
    """抓取网页内容并使用 unstructured 清洗为纯文本"""
    ...
```

### 6.4 飞书 MCP Server 工具定义

```python
@mcp.tool()
async def send_feishu_card(
    feishu_user_id: str,
    card_json: dict
) -> str:
    """向指定飞书用户发送交互卡片，返回 message_id"""
    ...

@mcp.tool()
async def update_feishu_card(token: str, card_json: dict) -> bool:
    """使用一次性 token 更新已发送的飞书卡片"""
    ...
```

---

## 7. 前端工程详细设计

### 7.1 页面路由设计

```mermaid
graph TD
    Root["/"]
    Root --> Login["/login\n登录页"]
    Root --> App["/app\n主应用（需认证）"]
    App --> Dashboard["/app/dashboard\n学习概览"]
    App --> Research["/app/research\n深度研究"]
    App --> Feynman["/app/feynman/:sessionId\n费曼对话"]
    App --> KnowledgeMap["/app/knowledge\n知识导图"]
    App --> Profile["/app/profile\n用户设置"]
```

### 7.2 核心组件树

```mermaid
graph TD
    AppShell["AppShell\n全局布局 + 导航"]

    AppShell --> ResearchPage["ResearchPage"]
    ResearchPage --> TopicInput["TopicInput\n主题输入框"]
    ResearchPage --> ResearchProgress["ResearchProgress\n实时进度卡片"]
    ResearchPage --> ResearchResult["ResearchResult\n研究报告预览"]

    AppShell --> FeynmanPage["FeynmanPage"]
    FeynmanPage --> VoiceInput["VoiceInput\n语音输入模块"]
    FeynmanPage --> ChatBubbles["ChatBubbles\n三方对话气泡流"]
    ChatBubbles --> StudentBubble["StudentBubble\n小学生 Agent 消息"]
    ChatBubbles --> TeacherBubble["TeacherBubble\n老师 Agent 消息"]
    ChatBubbles --> UserBubble["UserBubble\n用户消息"]
    FeynmanPage --> SessionControls["SessionControls\n结束/保存会话"]

    AppShell --> KnowledgeMapPage["KnowledgeMapPage"]
    KnowledgeMapPage --> FlowCanvas["FlowCanvas\n@xyflow/react 画布"]
    FlowCanvas --> KnowledgeNode["KnowledgeNode\n自定义节点"]
    FlowCanvas --> NodeSidebar["NodeSidebar\n节点详情抽屉"]
    FlowCanvas --> MapToolbar["MapToolbar\n布局切换/全屏"]
    KnowledgeMapPage --> BKTIndicator["BKTIndicator\n掌握度热力色"]
```

### 7.3 语音输入模块详细设计

```mermaid
flowchart TD
    Start["用户点击麦克风按钮"]
    Start --> CheckAPI{"检查 window.SpeechRecognition\n是否可用？"}

    CheckAPI -->|"是（默认路径）"| WebSpeech["使用 Web Speech API\nwindow.SpeechRecognition"]
    CheckAPI -->|"否"| CheckSetting{"用户是否开启\n本地 Whisper 模式？"}

    CheckSetting -->|"是"| LoadModel{"@huggingface/transformers\nWhisper 模型是否已缓存？"}
    CheckSetting -->|"否"| CloudWhisper["调用后端\n/api/speech/transcribe\nFaster-Whisper 云端"]

    LoadModel -->|"未缓存"| ShowWarning["显示资源提示弹窗\n约 150-400MB 下载"]
    ShowWarning --> UserConfirm{"用户确认？"}
    UserConfirm -->|"取消"| CloudWhisper
    UserConfirm -->|"确认"| DownloadModel["下载并缓存\nopenai/whisper-base\nWebGPU 推理"]
    DownloadModel --> LocalWhisper["本地 Whisper\nWebGPU 推理"]
    LoadModel -->|"已缓存"| LocalWhisper

    WebSpeech & LocalWhisper & CloudWhisper --> TextResult["获得转录文本"]
    TextResult --> AppendToInput["填入对话输入框"]
```

### 7.4 React Flow 知识导图设计

```mermaid
graph LR
    subgraph 数据流
        BackendJSON["后端 JSON\n{nodes[], edges[]}"]
        BackendJSON --> Transform["transformToFlow()\n节点坐标计算"]
        Transform -->|"树状结构"| Dagre["Dagre 布局引擎\n@dagrejs/dagre"]
        Transform -->|"复杂依赖图"| Elk["ELK 布局引擎\nelkjs"]
        Dagre & Elk --> FlowState["useNodesState\nuseEdgesState"]
    end

    subgraph 渲染层
        FlowState --> ReactFlow["@xyflow/react\nReactFlow 组件"]
        ReactFlow --> NodeTypes["自定义节点类型\nKnowledgeNode\nBKT 热力色标注"]
        ReactFlow --> EdgeTypes["自定义边类型\n先决条件虚线\n强依赖实线"]
        ReactFlow --> Controls["Controls 组件\n缩放/全屏"]
        ReactFlow --> MiniMap["MiniMap 组件\n全局鸟瞰"]
    end

    subgraph 交互
        NodeClick["点击节点"] --> Sidebar["NodeSidebar 抽屉\n知识点详情 + BKT 状态"]
        NodeHover["悬停节点"] --> Tooltip["Tooltip\n学习状态摘要"]
    end
```

### 7.5 状态管理（Zustand）设计

```mermaid
graph TD
    subgraph Zustand Stores
        AuthStore["authStore\nuser, token, refresh()"]
        ResearchStore["researchStore\nsessions[], currentSession\nstartResearch(), pollStatus()"]
        FeynmanStore["feynmanStore\nmessages[], speaker\nsendMessage(), endSession()"]
        KnowledgeStore["knowledgeStore\nnodes[], edges[]\nfetchMap(), updateBKT()"]
    end

    subgraph React Query
        RQ["useQuery / useMutation\n服务端数据缓存\n自动重试/失效"]
    end

    subgraph WebSocket
        WSHook["useWebSocket(sessionId)\n实时进度订阅"]
    end

    ResearchStore --> RQ
    FeynmanStore --> WSHook
    KnowledgeStore --> RQ
```

---

## 8. Agent 工作流详细设计

### 8.1 深度研究 Agent — StateGraph

#### 状态定义

```python
class ResearchState(TypedDict):
    user_id: str
    thread_id: str
    topic: str
    is_cold_start: bool            # 知识库为空标志
    research_plan: list[dict]      # DAG 节点列表 [{id, title, deps:[]}]
    current_node_index: int
    search_results: dict[str, list]  # node_id -> chunks
    researcher_outputs: dict[str, str]  # node_id -> report
    final_report: str
    stored_vector_ids: list[str]
    error: str | None
    progress_pct: int              # 0-100，推送至前端
```

#### 状态图流程

```mermaid
stateDiagram-v2
    [*] --> CheckColdStart

    CheckColdStart --> ColdStartNotify : 知识库为空
    CheckColdStart --> GeneratePlan : 知识库非空

    ColdStartNotify --> GeneratePlan : 通知用户后继续

    GeneratePlan --> PlanReview : 规划者生成 DAG
    PlanReview --> MapResearchers : 用户确认（可选）
    PlanReview --> GeneratePlan : 重新规划

    MapResearchers --> ExecuteNode : 按拓扑排序取下一节点
    ExecuteNode --> SearchGapFill : Searcher 执行搜索
    SearchGapFill --> SynthesizeNode : Researcher 综合报告
    SynthesizeNode --> CheckMoreNodes : 当前节点完成

    CheckMoreNodes --> ExecuteNode : 还有未完成节点
    CheckMoreNodes --> FinalSynthesize : 所有节点完成

    FinalSynthesize --> StoreToVectorDB : 生成总报告
    StoreToVectorDB --> WaitIndexReady : 写入 Qdrant
    WaitIndexReady --> NotifyComplete : 索引就绪
    NotifyComplete --> [*]

    ExecuteNode --> HandleError : 节点执行失败
    HandleError --> ExecuteNode : 重试（max 3次）
    HandleError --> SkipNode : 超过重试次数
    SkipNode --> CheckMoreNodes
```

### 8.2 费曼对话 Agent — StateGraph

#### 状态定义

```python
class FeynmanState(TypedDict):
    user_id: str
    thread_id: str
    topic: str
    knowledge_node_id: str
    knowledge_context: str         # 从向量库检索的权威内容
    messages: list[dict]           # [{role, content, speaker, timestamp}]
    current_speaker: str           # "user" | "student_agent" | "teacher_agent"
    dialog_depth: int
    max_depth: int                 # 默认 20 轮
    last_user_explanation: str
    fact_check_triggered: bool     # 老师 Agent 是否介入
    session_complete: bool
    session_summary: str | None
```

#### 状态图流程

```mermaid
stateDiagram-v2
    [*] --> LoadContext

    LoadContext --> WaitUserExplanation : 检索知识上下文完成

    WaitUserExplanation --> StudentQuestion : 用户提交解释
    StudentQuestion --> EvaluateExplanation : 小学生 Agent 提问

    EvaluateExplanation --> TeacherIntervene : 发现事实错误或用户僵局
    EvaluateExplanation --> WaitUserExplanation : 解释基本正确，继续追问

    TeacherIntervene --> WaitUserExplanation : 老师 Agent 纠正/提示后继续

    WaitUserExplanation --> CheckDepth : 用户每次回答后检查

    CheckDepth --> WaitUserExplanation : 深度未达阈值
    CheckDepth --> TriggerSummary : 达到 max_depth 或用户主动结束

    TriggerSummary --> SaveSummary : 总结 Agent 生成学习小结
    SaveSummary --> TriggerEval : 小结入库完成
    TriggerEval --> [*] : 触发评估 Agent
```

### 8.3 评估 Agent + BKT — StateGraph

```mermaid
stateDiagram-v2
    [*] --> LoadReferences

    LoadReferences --> ScoreFactual : 从向量库取权威切片

    ScoreFactual --> ScoreClarity : CoT 评估事实准确性
    ScoreClarity --> ScoreCompleteness : CoT 评估表达精简度
    ScoreCompleteness --> AggregateScore : CoT 评估系统完整度

    AggregateScore --> UpdateBKT : 加权计算综合分数

    UpdateBKT --> CheckThreshold : 贝叶斯后验更新 P(L_t)

    CheckThreshold --> TriggerReview : P(L_t) < 0.75
    CheckThreshold --> NotifyMastered : P(L_t) >= 0.75

    TriggerReview --> EnqueueReviewTask : 写入复习队列
    EnqueueReviewTask --> SendFeishuAlert : 发送飞书提醒

    NotifyMastered --> UpdateKnowledgeMap : 更新导图节点颜色
    SendFeishuAlert --> UpdateKnowledgeMap

    UpdateKnowledgeMap --> [*]
```

### 8.4 飞书异步回调流程

```mermaid
sequenceDiagram
    actor User as 用户（飞书）
    participant Feishu as 飞书服务器
    participant GW as FastAPI 网关
    participant Queue as Redis 队列
    participant Worker as Celery Worker
    participant LG as LangGraph

    User->>Feishu: 点击卡片"启动复习"按钮
    Feishu->>GW: POST /webhooks/feishu\n{action.value, token, user_id}
    GW->>Queue: enqueue process_feishu_action(action, token, user_id)
    GW-->>Feishu: HTTP 200 + 更新卡片为"处理中..."
    Feishu-->>User: 卡片显示 Loading 状态

    Queue->>Worker: 消费任务
    Worker->>LG: 启动对应 StateGraph
    LG->>LG: 执行 Agent 推理（数十秒）
    LG-->>Worker: 返回结果

    Worker->>Feishu: PATCH /card/update\n使用 token + 新卡片 JSON
    Feishu-->>User: 卡片更新为学习报告/导图链接
```

---

## 9. 数据库与持久化设计

### 9.1 PostgreSQL ER 图

```mermaid
erDiagram
    users {
        uuid id PK
        string email UK
        string hashed_password
        string feishu_user_id
        string feishu_open_id
        timestamp created_at
        timestamp updated_at
    }

    learning_sessions {
        uuid id PK
        uuid user_id FK
        string topic
        string status
        text final_report
        timestamp started_at
        timestamp completed_at
    }

    knowledge_nodes {
        uuid id PK
        uuid session_id FK
        uuid user_id FK
        string title
        string level
        string parent_id
        jsonb metadata
        timestamp created_at
    }

    bkt_states {
        uuid id PK
        uuid user_id FK
        uuid knowledge_node_id FK
        float p_l0
        float p_t
        float p_g
        float p_s
        float p_lt
        int interaction_count
        timestamp last_interaction
        timestamp updated_at
    }

    review_queue {
        uuid id PK
        uuid user_id FK
        uuid knowledge_node_id FK
        timestamp scheduled_at
        string status
        timestamp completed_at
    }

    feishu_tokens {
        uuid id PK
        uuid user_id FK
        string message_id
        string token
        boolean used
        timestamp expires_at
        timestamp created_at
    }

    users ||--o{ learning_sessions : "拥有"
    users ||--o{ bkt_states : "维护"
    users ||--o{ review_queue : "待复习"
    users ||--o{ feishu_tokens : "关联"
    learning_sessions ||--o{ knowledge_nodes : "包含"
    knowledge_nodes ||--|| bkt_states : "对应"
    knowledge_nodes ||--o{ review_queue : "进入"
```

### 9.2 Qdrant Collection 设计

```mermaid
graph TB
    subgraph 用户私有知识库
        UC["Collection: user_{user_id}_knowledge"]
        UC --> UV["向量维度: 1536\nOpenAI text-embedding-3-small\n或 768 本地模型"]
        UC --> UP["Payload 字段:\n- document_id: str\n- session_id: str\n- chunk_type: research|summary\n- topic: str\n- source_url: str\n- timestamp: int\n- chunk_index: int"]
        UC --> UI["索引: HNSW\nm=16, ef_construct=100"]
    end

    subgraph 公共种子知识库
        PC["Collection: public_knowledge"]
        PC --> PP["Payload:\n- domain: str\n- source: str\n- language: str"]
    end

    subgraph 查询模式
        QM1["用户私有查询:\nfilter={user_id}\ntop_k=5"]
        QM2["混合查询:\n私有 + 公共合并\n去重后重排"]
    end
```

---

## 10. 安全与认证设计

### 10.1 JWT 认证完整流程

```mermaid
sequenceDiagram
    actor User as 用户浏览器
    participant API as FastAPI
    participant DB as PostgreSQL
    participant Redis2 as Redis

    User->>API: POST /auth/login\n{email, password}
    API->>DB: 查询用户，校验 bcrypt hash
    DB-->>API: 用户记录
    API->>API: 签发 Access Token (15min)\n签发 Refresh Token (7d)
    API-->>User: {access_token, refresh_token}

    Note over User,API: 后续 API 请求
    User->>API: GET /api/knowledge/map\nAuthorization: Bearer {access_token}
    API->>API: JWT 中间件验证签名\n提取 user_id
    API->>API: 注入 current_user 依赖
    API-->>User: 响应数据

    Note over User,API: Access Token 过期后
    User->>API: POST /auth/refresh\n{refresh_token}
    API->>Redis2: 检查 refresh_token 是否已被吊销
    Redis2-->>API: 未吊销
    API-->>User: 新 access_token

    Note over User,API: 登出
    User->>API: POST /auth/logout
    API->>Redis2: 将 refresh_token 加入黑名单
    API-->>User: 204 No Content
```

### 10.2 多用户数据隔离策略

```mermaid
graph TB
    subgraph 请求进入
        Req["HTTP 请求\nBearer Token"]
        Req --> JWT["JWT 解码\n提取 user_id"]
    end

    subgraph 数据访问控制
        JWT --> VectorAccess["向量查询\n强制 filter={user_id}\n禁止跨用户查询"]
        JWT --> DBAccess["SQL 查询\nWHERE user_id = :uid\nSQLAlchemy 注入"]
        JWT --> MCPAccess["MCP 工具调用\nuser_id 随请求透传\nServer 内部二次校验"]
    end

    subgraph Qdrant 隔离
        VectorAccess --> OwnCollection["优先查询\nuser_{user_id}_knowledge"]
        VectorAccess --> PublicCollection["次查\npublic_knowledge（只读）"]
    end
```

---

## 11. API 接口设计

### 11.1 API 总览

```mermaid
graph LR
    subgraph 认证
        A1["POST /auth/login"]
        A2["POST /auth/refresh"]
        A3["POST /auth/logout"]
    end

    subgraph 研究工作流
        R1["POST /api/research/start\n{topic} → {session_id}"]
        R2["GET /api/research/{id}/status\n→ {progress, status}"]
        R3["GET /api/research/{id}/report\n→ {markdown_report}"]
    end

    subgraph 费曼对话
        F1["POST /api/feynman/start\n{knowledge_node_id} → {thread_id}"]
        F2["POST /api/feynman/message\n{thread_id, content} → {agent_reply}"]
        F3["POST /api/feynman/end\n{thread_id} → {summary_id}"]
        F4["WS /ws/feynman/{thread_id}\n流式对话推送"]
    end

    subgraph 知识管理
        K1["GET /api/knowledge/map\n→ {nodes[], edges[]}"]
        K2["GET /api/knowledge/nodes/{id}\n→ {node_detail, bkt_state}"]
        K3["GET /api/knowledge/review-queue\n→ {items[]}"]
    end

    subgraph 飞书 Webhook
        W1["POST /webhooks/feishu\n{card.action.trigger}"]
    end
```

### 11.2 关键请求/响应 Schema

```python
# models/schemas.py

class StartResearchRequest(BaseModel):
    topic: str = Field(min_length=2, max_length=200)

class StartResearchResponse(BaseModel):
    session_id: str
    thread_id: str
    is_cold_start: bool
    message: str

class KnowledgeMapResponse(BaseModel):
    nodes: list[KnowledgeNodeDTO]
    edges: list[KnowledgeEdgeDTO]

class KnowledgeNodeDTO(BaseModel):
    id: str
    title: str
    level: str              # "core" | "foundation" | "application"
    mastery: float          # P(L_t)，0.0~1.0
    needs_review: bool
    position: dict          # {x: float, y: float}

class BKTStateResponse(BaseModel):
    knowledge_node_id: str
    p_lt: float             # 当前掌握概率
    p_l0: float
    p_t: float
    p_g: float
    p_s: float
    interaction_count: int
    last_interaction: datetime
```

---

## 12. 部署架构设计

### 12.1 Docker Compose 服务拓扑

```mermaid
graph TB
    subgraph docker-compose 网络: ai_learning_net
        Nginx["nginx:1.27\n:80 → fastapi:8000\n:80 → frontend:5173"]

        FastAPI["fastapi\napp/main.py\nPython 3.12\n:8000"]

        CeleryW["celery-worker\n同镜像 fastapi\nconcurrency=4"]

        Redis["redis:7.4\n:6379\nBroker + Cache"]

        Qdrant["qdrant/qdrant:v1.17\n:6333 (HTTP)\n:6334 (gRPC)"]

        PG["postgres:17\n:5432"]

        Frontend["node:22-alpine\nvite preview\n:5173"]

        MCPKb["mcp-kb\nmcp_servers/kb_server.py\nstdio"]

        MCPSearch["mcp-search\nmcp_servers/search_server.py\nstdio"]

        MCPFeishu["mcp-feishu\nmcp_servers/feishu_server.py\nstdio"]
    end

    Nginx --> FastAPI
    Nginx --> Frontend
    FastAPI --> Redis
    FastAPI --> PG
    FastAPI --> Qdrant
    CeleryW --> Redis
    CeleryW --> PG
    CeleryW --> Qdrant
    CeleryW -->|"subprocess"| MCPKb
    CeleryW -->|"subprocess"| MCPSearch
    CeleryW -->|"subprocess"| MCPFeishu
    MCPKb --> Qdrant
```

### 12.2 docker-compose.yml 核心片段

```yaml
# infra/docker-compose.yml
version: "3.9"

services:
  nginx:
    image: nginx:1.27
    ports: ["80:80"]
    volumes: ["./nginx/nginx.conf:/etc/nginx/nginx.conf:ro"]
    depends_on: [fastapi, frontend]

  fastapi:
    build:
      context: ../backend
      dockerfile: ../infra/dockerfiles/Dockerfile.backend
    environment:
      - DATABASE_URL=postgresql+asyncpg://postgres:${PG_PASSWORD}@postgres:5432/ai_learning
      - REDIS_URL=redis://redis:6379/0
      - QDRANT_URL=http://qdrant:6333
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - JWT_SECRET=${JWT_SECRET}
      - LANGSMITH_API_KEY=${LANGSMITH_API_KEY}
    depends_on: [postgres, redis, qdrant]

  celery-worker:
    build:
      context: ../backend
      dockerfile: ../infra/dockerfiles/Dockerfile.backend
    command: celery -A app.workers.celery_app worker --loglevel=info -c 4
    environment: *fastapi-env
    depends_on: [redis, postgres, qdrant]

  redis:
    image: redis:7.4-alpine
    command: redis-server --maxmemory 512mb --maxmemory-policy allkeys-lru

  qdrant:
    image: qdrant/qdrant:v1.17
    volumes: ["qdrant_data:/qdrant/storage"]
    ports: ["6333:6333"]

  postgres:
    image: postgres:17-alpine
    environment:
      POSTGRES_DB: ai_learning
      POSTGRES_PASSWORD: ${PG_PASSWORD}
    volumes: ["pg_data:/var/lib/postgresql/data"]

  frontend:
    build:
      context: ../frontend
      dockerfile: ../infra/dockerfiles/Dockerfile.frontend

volumes:
  qdrant_data:
  pg_data:
```

### 12.3 环境变量清单

```
# .env（禁止提交到代码仓库）

# LLM
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...      # 备用模型

# 数据库
PG_PASSWORD=strong_password_here
REDIS_URL=redis://redis:6379/0

# 安全
JWT_SECRET=random_256bit_secret
JWT_ALGORITHM=HS256

# 飞书
FEISHU_APP_ID=cli_xxx
FEISHU_APP_SECRET=xxx
FEISHU_VERIFY_TOKEN=xxx

# 搜索
TAVILY_API_KEY=tvly-xxx

# 可观测性
LANGSMITH_API_KEY=ls__xxx
LANGSMITH_PROJECT=ai-learning-system
OTEL_EXPORTER_OTLP_ENDPOINT=http://otel-collector:4317

# 模型配置
PLANNER_MODEL=gpt-4o
SEARCHER_MODEL=gpt-4o-mini
RESEARCHER_MODEL=gpt-4o-mini
TEACHER_MODEL=gpt-4o
JUDGE_MODEL=gpt-4o
EMBEDDING_MODEL=text-embedding-3-small
```

---

## 13. 可观测性设计

### 13.1 追踪架构

```mermaid
graph LR
    subgraph 追踪数据源
        LG["LangGraph\nAgent 执行"]
        API["FastAPI\nHTTP 请求"]
        CW["Celery\n任务执行"]
    end

    subgraph 追踪后端（二选一）
        LS["LangSmith\nLLM 专用追踪\n含 Token 成本分析"]
        OTEL["OpenTelemetry\n通用 APM\n→ Grafana / Jaeger"]
    end

    subgraph 指标
        M1["langgraph.node.latency_ms\n每节点执行耗时"]
        M2["llm.token.input / output\nToken 消耗统计"]
        M3["agent.error_count\n失败节点计数"]
        M4["bkt.p_lt.distribution\n知识掌握度分布"]
    end

    LG -->|"LANGSMITH_TRACING=true"| LS
    LG & API & CW -->|"OTel SDK"| OTEL
    LS & OTEL --> M1 & M2 & M3 & M4
```

### 13.2 结构化日志格式

```json
{
  "timestamp": "2026-03-16T10:30:00Z",
  "level": "INFO",
  "run_id": "run-abc123",
  "thread_id": "u42_feynman_20260316T103000Z",
  "node_name": "student_agent",
  "user_id": "u42",
  "latency_ms": 1250,
  "token_input": 512,
  "token_output": 128,
  "model": "gpt-4o-mini",
  "error_type": null
}
```

### 13.3 告警规则

| 告警名称 | 触发条件 | 处理动作 |
|----------|----------|----------|
| 节点连续失败 | 同一节点 3 次连续 error | 降级至简单模式，通知开发者 |
| Token 超额 | 单次工作流 > 50k tokens | 中断并通知用户简化任务 |
| Qdrant 延迟 | p99 查询延迟 > 500ms | 告警 + 自动扩容预案 |
| BKT 更新失败 | bkt_update 事务失败 | 重试 3 次后写入死信队列 |

---

## 14. 错误处理与降级策略

### 14.1 LLM 调用降级链

```mermaid
flowchart TD
    Call["LLM 调用请求"]
    Call --> Try1["尝试 Primary 模型\ngpt-4o / claude-opus-4-6"]
    Try1 -->|"成功"| Done["返回结果"]
    Try1 -->|"超时 / 503"| Try2["降级 Fallback 模型\ngpt-4o-mini"]
    Try2 -->|"成功"| Done
    Try2 -->|"失败"| Try3["降级本地 GGUF\nllama-3.1-8b-instruct.Q4"]
    Try3 -->|"成功"| Done
    Try3 -->|"失败"| UserError["返回 503\n告知用户稍后重试"]
```

### 14.2 Celery 任务重试策略

```python
@celery_app.task(
    bind=True,
    max_retries=3,
    default_retry_delay=10,    # 首次重试延迟 10s
    retry_backoff=True,        # 指数退避
    retry_backoff_max=300,     # 最大等待 5min
    acks_late=True             # 任务完成后才确认，防止 Worker 崩溃丢任务
)
def run_research_agent(self, ...):
    try:
        ...
    except (RateLimitError, ServiceUnavailableError) as exc:
        raise self.retry(exc=exc)
    except Exception as exc:
        # 不可恢复错误，写入 PostgreSQL error log
        log_task_failure(task_id=self.request.id, error=str(exc))
        raise
```

### 14.3 向量数据库写入幂等保障

```python
async def store_knowledge_idempotent(
    content: str,
    document_id: str,   # 调用方生成的稳定哈希（如 sha256(content)）
    user_id: str,
    metadata: dict
):
    """
    先检查 document_id 是否已存在，存在则跳过，
    防止网络抖动或 Celery 重试导致重复写入。
    """
    existing = await qdrant.scroll(
        collection_name=f"user_{user_id}_knowledge",
        scroll_filter=Filter(must=[FieldCondition(
            key="document_id", match=MatchValue(value=document_id)
        )]),
        limit=1
    )
    if existing[0]:
        return existing[0][0].id   # 已存在，直接返回
    # 不存在，执行写入
    return await qdrant.upsert(...)
```

---

*本文档持续更新，如有架构调整请同步修改对应章节，并在文档头部更新版本号与日期。*
