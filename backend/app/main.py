"""FastAPI 应用工厂

挂载所有路由、中间件和全局配置。
健康检查端点：GET /health
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.routers import auth, evaluation, feynman, knowledge, research, webhooks

app = FastAPI(
    title="模块化多智能体辅助学习系统",
    description="AI-powered modular multi-agent learning system built with LangGraph + MCP",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# ─── Middleware ───────────────────────────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.APP_ENV == "development" else settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Routers ─────────────────────────────────────────────────────────────────

app.include_router(auth.router, prefix="/auth", tags=["认证"])
app.include_router(research.router, prefix="/api/research", tags=["深度研究"])
app.include_router(feynman.router, prefix="/api/feynman", tags=["费曼对话"])
app.include_router(knowledge.router, prefix="/api/knowledge", tags=["知识管理"])
app.include_router(evaluation.router, prefix="/api/eval", tags=["评估"])
app.include_router(webhooks.router, prefix="/webhooks", tags=["Webhooks"])

# WebSocket router is included separately to avoid prefix issues
from app.routers import websocket  # noqa: E402

app.include_router(websocket.router, tags=["WebSocket"])


# ─── Health Check ─────────────────────────────────────────────────────────────

@app.get("/health", tags=["系统"])
async def health_check() -> dict:
    """服务健康检查端点"""
    return {"status": "ok", "version": "0.1.0"}
