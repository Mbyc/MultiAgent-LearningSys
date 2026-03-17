"""FastAPI application entrypoint."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.routers import auth, evaluation, feynman, knowledge, research, webhooks, websocket

app = FastAPI(
    title="AI Learning Backend",
    description="Modular multi-agent learning system built with FastAPI, LangGraph and MCP.",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.APP_ENV == "development" else settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(research.router, prefix="/api/research", tags=["research"])
app.include_router(feynman.router, prefix="/api/feynman", tags=["feynman"])
app.include_router(knowledge.router, prefix="/api/knowledge", tags=["knowledge"])
app.include_router(evaluation.router, prefix="/api/eval", tags=["evaluation"])
app.include_router(webhooks.router, prefix="/webhooks", tags=["webhooks"])
app.include_router(websocket.router, tags=["websocket"])


@app.get("/health", tags=["system"])
async def health_check() -> dict[str, str]:
    """Lightweight health probe used by the API and containers."""
    return {"status": "ok", "version": "0.1.0"}
