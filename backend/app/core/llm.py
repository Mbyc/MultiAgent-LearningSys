"""LLM factory with runtime overrides and graceful fallback."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from functools import lru_cache
from typing import Any

from app.core.config import settings
from app.core.logging import log_event

try:
    from langchain_openai import ChatOpenAI
except Exception:  # pragma: no cover
    ChatOpenAI = None


@dataclass(frozen=True)
class LLMRuntimeConfig:
    api_key: str = ""
    api_base: str = ""
    planner_model: str = ""
    searcher_model: str = ""
    researcher_model: str = ""
    teacher_model: str = ""
    judge_model: str = ""


def default_llm_config() -> LLMRuntimeConfig:
    return LLMRuntimeConfig(
        api_key=settings.OPENAI_API_KEY,
        api_base=settings.OPENAI_API_BASE,
        planner_model=settings.PLANNER_MODEL,
        searcher_model=settings.SEARCHER_MODEL,
        researcher_model=settings.RESEARCHER_MODEL,
        teacher_model=settings.TEACHER_MODEL,
        judge_model=settings.JUDGE_MODEL,
    )


def merge_llm_config(*configs: LLMRuntimeConfig | None) -> LLMRuntimeConfig:
    merged = asdict(default_llm_config())
    for config in configs:
        if config is None:
            continue
        for field_name, value in asdict(config).items():
            normalized = str(value).strip()
            if normalized:
                merged[field_name] = normalized
    return LLMRuntimeConfig(**merged)


def resolve_llm_config(*configs: LLMRuntimeConfig | None) -> LLMRuntimeConfig:
    return merge_llm_config(*configs)


def serialize_llm_config(config: LLMRuntimeConfig) -> dict[str, str]:
    return {key: str(value) for key, value in asdict(config).items()}


def deserialize_llm_config(payload: dict[str, Any] | None) -> LLMRuntimeConfig:
    if not payload:
        return LLMRuntimeConfig()
    return LLMRuntimeConfig(
        api_key=str(payload.get("api_key", "") or ""),
        api_base=str(payload.get("api_base", "") or ""),
        planner_model=str(payload.get("planner_model", "") or ""),
        searcher_model=str(payload.get("searcher_model", "") or ""),
        researcher_model=str(payload.get("researcher_model", "") or ""),
        teacher_model=str(payload.get("teacher_model", "") or ""),
        judge_model=str(payload.get("judge_model", "") or ""),
    )


class RoutedLLM:
    """Route node invocations to the configured model name for that workflow step."""

    def __init__(self, config: LLMRuntimeConfig | None = None) -> None:
        self.config = resolve_llm_config(config)
        self._clients: dict[str, Any] = {}

    def _model_name_for_node(self, node_name: str) -> str:
        if node_name == "generate_plan":
            return self.config.planner_model
        if node_name == "teacher_intervene":
            return self.config.teacher_model
        if node_name in {"score_factual", "score_clarity", "score_completeness"}:
            return self.config.judge_model
        if node_name == "student_question":
            return self.config.searcher_model
        return self.config.researcher_model

    def _get_client(self, model_name: str) -> Any:
        if ChatOpenAI is None or not self.config.api_key:
            return None

        client = self._clients.get(model_name)
        if client is None:
            client_kwargs: dict[str, Any] = {
                "model": model_name,
                "api_key": self.config.api_key,
                "temperature": 0,
            }
            if self.config.api_base:
                client_kwargs["openai_api_base"] = self.config.api_base

            client = ChatOpenAI(**client_kwargs)
            self._clients[model_name] = client
        return client

    def _fallback_model_name(self, node_name: str) -> str:
        if node_name in {"generate_plan", "teacher_intervene"}:
            return self.config.searcher_model
        return self.config.searcher_model

    async def ainvoke(self, messages: Any, **kwargs: Any) -> Any:
        node_name = str(kwargs.get("node_name", ""))
        client_kwargs = dict(kwargs)
        client_kwargs.pop("node_name", None)
        client_kwargs.pop("model_name_override", None)
        client_kwargs.pop("fallback_tier", None)
        model_name = str(
            kwargs.get("model_name_override")
            or (
                self._fallback_model_name(node_name)
                if kwargs.get("fallback_tier") == "secondary"
                else self._model_name_for_node(node_name)
            )
        )
        client = self._get_client(model_name)
        if client is None:
            raise RuntimeError("未配置可用的 LLM 提供方。请先在设置页填写 API Key。")
        try:
            return await client.ainvoke(messages, **client_kwargs)
        except Exception as exc:
            log_event(
                "warning",
                "llm_provider_error",
                logger_name="llm",
                node_name=node_name,
                model_name=model_name,
                fallback_tier=str(kwargs.get("fallback_tier", "primary")),
                error=str(exc),
            )
            raise


def _normalize_content(response: Any) -> str:
    content = getattr(response, "content", response)
    if isinstance(content, list):
        return " ".join(str(item) for item in content)
    return str(content)


@lru_cache(maxsize=1)
def _default_llm() -> RoutedLLM:
    return RoutedLLM()


def get_llm(config: LLMRuntimeConfig | None = None) -> RoutedLLM:
    """Return a routed LLM facade, optionally using runtime overrides."""
    if config is None:
        return _default_llm()
    return RoutedLLM(config)


async def validate_llm_connection(config: LLMRuntimeConfig | None = None) -> dict[str, str]:
    resolved = resolve_llm_config(config)
    if not resolved.api_key:
        raise RuntimeError("未提供模型 API Key。")

    llm = get_llm(resolved)
    response = await llm.ainvoke(
        "请只回复“连接成功”。",
        node_name="settings_test",
        model_name_override=resolved.researcher_model,
    )
    content = _normalize_content(response).strip()
    if not content:
        raise RuntimeError("模型返回了空响应。")

    return {
        "model": resolved.researcher_model,
        "api_base": resolved.api_base,
        "message": content,
    }
