"""Structured logging helpers with a JSON-lines fallback."""

from __future__ import annotations

import json
import logging
import sys
from datetime import UTC, datetime
from time import perf_counter
from typing import Any, Awaitable, Callable

try:
    import structlog
except Exception:  # pragma: no cover - optional dependency
    structlog = None


_CONFIGURED = False

_RESERVED_RECORD_KEYS = {
    "args",
    "created",
    "exc_info",
    "exc_text",
    "filename",
    "funcName",
    "levelname",
    "levelno",
    "lineno",
    "module",
    "msecs",
    "message",
    "msg",
    "name",
    "pathname",
    "process",
    "processName",
    "relativeCreated",
    "stack_info",
    "thread",
    "threadName",
}


class JsonFormatter(logging.Formatter):
    """Serialize log records into single-line JSON objects."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname.lower(),
            "logger": record.name,
            "event": getattr(record, "event", record.getMessage()),
            "message": record.getMessage(),
        }

        for key, value in record.__dict__.items():
            if key.startswith("_") or key in _RESERVED_RECORD_KEYS:
                continue
            payload[key] = value

        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)

        return json.dumps(payload, ensure_ascii=False, default=str)


def configure_logging(level: int | None = None) -> None:
    """Configure stdlib logging, with optional structlog integration."""
    global _CONFIGURED
    if _CONFIGURED:
        return

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())

    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.addHandler(handler)
    root_logger.setLevel(level or logging.INFO)

    if structlog is not None:
        structlog.configure(
            processors=[
                structlog.stdlib.filter_by_level,
                structlog.stdlib.add_logger_name,
                structlog.stdlib.add_log_level,
                structlog.processors.TimeStamper(fmt="iso", utc=True),
                structlog.processors.StackInfoRenderer(),
                structlog.processors.format_exc_info,
                structlog.processors.JSONRenderer(serializer=json.dumps),
            ],
            logger_factory=structlog.stdlib.LoggerFactory(),
            wrapper_class=structlog.stdlib.BoundLogger,
            cache_logger_on_first_use=True,
        )

    _CONFIGURED = True


def get_logger(name: str = "app") -> Any:
    configure_logging()
    if structlog is not None:
        return structlog.get_logger(name)
    return logging.getLogger(name)


def log_event(level: str, event: str, logger_name: str = "app", **fields: Any) -> None:
    """Emit a structured event through the configured logger."""
    logger = get_logger(logger_name)
    if structlog is not None and hasattr(logger, level):
        getattr(logger, level)(event, **fields)
        return

    stdlib_logger = logging.getLogger(logger_name)
    log_level = getattr(logging, level.upper(), logging.INFO)
    stdlib_logger.log(log_level, event, extra={"event": event, **fields})


def observe_async_node(
    session_type: str,
    node_name: str,
    fn: Callable[[dict[str, Any]], Awaitable[dict[str, Any]]],
) -> Callable[[dict[str, Any]], Awaitable[dict[str, Any]]]:
    """Wrap a LangGraph async node with entry/exit/error structured logs."""

    async def wrapper(state: dict[str, Any]) -> dict[str, Any]:
        run_id = state.get("thread_id") or state.get("session_id")
        start = perf_counter()
        log_event(
            "info",
            "stategraph_node_start",
            logger_name=f"agent.{session_type}",
            session_type=session_type,
            node_name=node_name,
            run_id=run_id,
            user_id=state.get("user_id"),
        )
        try:
            result = await fn(state)
        except Exception as exc:
            log_event(
                "error",
                "stategraph_node_error",
                logger_name=f"agent.{session_type}",
                session_type=session_type,
                node_name=node_name,
                run_id=run_id,
                user_id=state.get("user_id"),
                latency_ms=round((perf_counter() - start) * 1000, 2),
                error=str(exc),
            )
            raise

        log_event(
            "info",
            "stategraph_node_end",
            logger_name=f"agent.{session_type}",
            session_type=session_type,
            node_name=node_name,
            run_id=run_id,
            user_id=state.get("user_id"),
            latency_ms=round((perf_counter() - start) * 1000, 2),
            token_total=None,
        )
        return result

    return wrapper
