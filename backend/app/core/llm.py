"""LLM factory with model routing and graceful fallback."""

from __future__ import annotations

from functools import lru_cache
from typing import Any

from app.core.config import settings

try:
    from langchain_openai import ChatOpenAI
except Exception:  # pragma: no cover
    ChatOpenAI = None


class RoutedLLM:
    """Route node invocations to the configured model name for that workflow step."""

    def __init__(self) -> None:
        self._clients: dict[str, Any] = {}

    def _model_name_for_node(self, node_name: str) -> str:
        if node_name == "generate_plan":
            return settings.PLANNER_MODEL
        if node_name == "teacher_intervene":
            return settings.TEACHER_MODEL
        if node_name in {"score_factual", "score_clarity", "score_completeness"}:
            return settings.JUDGE_MODEL
        if node_name == "student_question":
            return settings.SEARCHER_MODEL
        return settings.RESEARCHER_MODEL

    def _get_client(self, model_name: str) -> Any:
        if ChatOpenAI is None or not settings.OPENAI_API_KEY:
            return None
        client = self._clients.get(model_name)
        if client is None:
            client = ChatOpenAI(model=model_name, api_key=settings.OPENAI_API_KEY, temperature=0)
            self._clients[model_name] = client
        return client

    async def ainvoke(self, messages: Any, **kwargs: Any) -> Any:
        model_name = self._model_name_for_node(str(kwargs.get("node_name", "")))
        client = self._get_client(model_name)
        if client is None:
            raise RuntimeError("No LLM provider configured")
        return await client.ainvoke(messages, **kwargs)


@lru_cache(maxsize=1)
def get_llm() -> RoutedLLM:
    """Return the shared routed LLM facade."""
    return RoutedLLM()
