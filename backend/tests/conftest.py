from __future__ import annotations

import json
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.sql import operators
from sqlalchemy.sql.dml import Delete
from sqlalchemy.sql.elements import BinaryExpression, BindParameter, BooleanClauseList, UnaryExpression

from app.core import llm as llm_core
from app.core import runtime_state
from app.core.checkpointer import get_checkpointer
from app.core.config import settings
from app.core.database import get_db
from app.main import app
from app.models.orm import BKTState, FeishuToken, KnowledgeNode, LearningSession, ReviewQueue, User
from app.routers import feynman
from app.services import vector_service
from app.workers import tasks
from tests.mocks.mock_llm import MockLLM

MODELS = (User, LearningSession, KnowledgeNode, BKTState, ReviewQueue, FeishuToken)


class FakeScalarResult:
    def __init__(self, rows: list[Any]) -> None:
        self._rows = rows

    def all(self) -> list[Any]:
        return list(self._rows)

    def first(self) -> Any | None:
        return self._rows[0] if self._rows else None


class FakeResult:
    def __init__(self, rows: list[Any], *, scalar_mode: bool) -> None:
        self._rows = rows
        self._scalar_mode = scalar_mode

    def scalar_one_or_none(self) -> Any | None:
        if not self._rows:
            return None
        return self._rows[0] if self._scalar_mode else self._rows[0][0]

    def scalars(self) -> FakeScalarResult:
        if self._scalar_mode:
            return FakeScalarResult(list(self._rows))
        return FakeScalarResult([row[0] for row in self._rows])

    def all(self) -> list[Any]:
        return list(self._rows)


class InMemoryStore:
    def __init__(self) -> None:
        self._data: dict[type[Any], dict[UUID, Any]] = {model: {} for model in MODELS}

    def _ensure_defaults(self, obj: Any) -> None:
        now = datetime.now(UTC)
        if getattr(obj, "id", None) is None:
            obj.id = uuid4()

        if isinstance(obj, User):
            obj.created_at = obj.created_at or now
            obj.updated_at = obj.updated_at or now
        elif isinstance(obj, LearningSession):
            obj.status = obj.status or "pending"
            obj.started_at = obj.started_at or now
        elif isinstance(obj, KnowledgeNode):
            obj.level = obj.level or "foundation"
            obj.created_at = obj.created_at or now
            obj.node_metadata = dict(obj.node_metadata or {})
        elif isinstance(obj, BKTState):
            obj.p_l0 = obj.p_l0 if obj.p_l0 is not None else 0.1
            obj.p_t = obj.p_t if obj.p_t is not None else 0.3
            obj.p_g = obj.p_g if obj.p_g is not None else 0.2
            obj.p_s = obj.p_s if obj.p_s is not None else 0.1
            obj.p_lt = obj.p_lt if obj.p_lt is not None else obj.p_l0
            obj.interaction_count = obj.interaction_count or 0
            obj.version = obj.version or 0
            obj.updated_at = obj.updated_at or now
        elif isinstance(obj, ReviewQueue):
            obj.status = obj.status or "pending"
        elif isinstance(obj, FeishuToken):
            obj.used = bool(obj.used)
            obj.created_at = obj.created_at or now

    def add(self, obj: Any) -> None:
        self._ensure_defaults(obj)
        self._data[type(obj)][obj.id] = obj

    def get(self, model: type[Any], key: UUID | str) -> Any | None:
        normalized = UUID(str(key)) if not isinstance(key, UUID) else key
        return self._data[model].get(normalized)

    def all(self, model: type[Any]) -> list[Any]:
        return list(self._data[model].values())


def _row_object_for_table(row: Any, table_name: str) -> Any:
    if isinstance(row, tuple):
        for item in row:
            if getattr(type(item), "__tablename__", None) == table_name:
                return item
        raise KeyError(table_name)
    if getattr(type(row), "__tablename__", None) == table_name:
        return row
    raise KeyError(table_name)


def _resolve_value(row: Any, expression: Any) -> Any:
    if isinstance(expression, BindParameter):
        return expression.value
    if isinstance(expression, UnaryExpression):
        return _resolve_value(row, expression.element)
    if hasattr(expression, "table") and hasattr(expression, "key"):
        return getattr(_row_object_for_table(row, expression.table.name), expression.key)
    return expression


def _matches(row: Any, criterion: Any) -> bool:
    if isinstance(criterion, BooleanClauseList):
        if criterion.operator is operators.and_:
            return all(_matches(row, item) for item in criterion.clauses)
        if criterion.operator is operators.or_:
            return any(_matches(row, item) for item in criterion.clauses)
    if isinstance(criterion, BinaryExpression):
        left = _resolve_value(row, criterion.left)
        right = _resolve_value(row, criterion.right)
        operator = criterion.operator
        if operator is operators.eq:
            return left == right
        if operator is operators.lt:
            return left < right
        if operator is operators.le:
            return left <= right
        if operator is operators.gt:
            return left > right
        if operator is operators.ge:
            return left >= right
        if operator is operators.in_op:
            return left in right
        if operator is operators.is_:
            return left is right
    raise NotImplementedError(f"Unsupported SQLAlchemy criterion: {criterion!r}")


class FakeAsyncSession:
    def __init__(self, store: InMemoryStore) -> None:
        self.store = store

    def add(self, obj: Any) -> None:
        self.store.add(obj)

    async def commit(self) -> None:
        return None

    async def refresh(self, obj: Any) -> None:
        self.store.add(obj)

    async def flush(self) -> None:
        return None

    async def rollback(self) -> None:
        return None

    async def close(self) -> None:
        return None

    async def delete(self, obj: Any) -> None:
        model_store = self.store._data[type(obj)]
        model_store.pop(obj.id, None)

    async def get(self, model: type[Any], key: UUID | str) -> Any | None:
        return self.store.get(model, key)

    async def execute(self, statement: Any) -> FakeResult:
        if isinstance(statement, Delete):
            table_name = statement.table.name
            model = next(model for model in MODELS if getattr(model, "__tablename__", None) == table_name)
            rows = self.store.all(model)
            for criterion in statement._where_criteria:
                rows = [row for row in rows if _matches(row, criterion)]
            for row in rows:
                self.store._data[model].pop(row.id, None)
            return FakeResult([], scalar_mode=True)

        entities = [item["entity"] for item in statement.column_descriptions if item.get("entity") is not None]
        scalar_mode = len(entities) == 1

        if scalar_mode:
            rows: list[Any] = self.store.all(entities[0])
        elif len(entities) == 2:
            rows = [(left, right) for left in self.store.all(entities[0]) for right in self.store.all(entities[1])]
            for _, on_clause, _, _ in getattr(statement, "_setup_joins", ()):
                rows = [row for row in rows if _matches(row, on_clause)]
        else:
            raise NotImplementedError(f"Unsupported entity selection: {entities!r}")

        for criterion in statement._where_criteria:
            rows = [row for row in rows if _matches(row, criterion)]

        for ordering in reversed(statement._order_by_clauses):
            reverse = isinstance(ordering, UnaryExpression) and ordering.modifier is operators.desc_op
            target = ordering.element if isinstance(ordering, UnaryExpression) else ordering
            rows.sort(key=lambda row: _resolve_value(row, target), reverse=reverse)

        return FakeResult(rows, scalar_mode=scalar_mode)


class FakeSessionFactory:
    def __init__(self, store: InMemoryStore) -> None:
        self.store = store

    def __call__(self) -> "FakeSessionContextManager":
        return FakeSessionContextManager(self.store)


class FakeSessionContextManager:
    def __init__(self, store: InMemoryStore) -> None:
        self.store = store

    async def __aenter__(self) -> FakeAsyncSession:
        return FakeAsyncSession(self.store)

    async def __aexit__(self, exc_type, exc, tb) -> bool:
        return False


@pytest.fixture(autouse=True)
def reset_in_memory_state() -> None:
    runtime_state._LOCAL_STORE.clear()
    runtime_state._LOCAL_CHANNELS.clear()
    runtime_state._LOCAL_LISTS.clear()
    runtime_state._ASYNC_REDIS_CLIENTS.clear()
    runtime_state._SYNC_REDIS_CLIENT = None
    vector_service._MEMORY_STORE.clear()
    vector_service._QDRANT_CLIENT = False
    get_checkpointer.cache_clear()


@pytest.fixture
def fake_store() -> InMemoryStore:
    return InMemoryStore()


@pytest.fixture
def mock_llm() -> MockLLM:
    return MockLLM(
        {
            "generate_plan": json.dumps(
                {
                    "nodes": [
                        {"id": "foundations", "title": "Foundations", "level": "foundation", "deps": []},
                        {"id": "mechanics", "title": "Mechanics", "level": "core", "deps": ["foundations"]},
                        {
                            "id": "applications",
                            "title": "Applications",
                            "level": "application",
                            "deps": ["mechanics"],
                        },
                    ]
                }
            ),
            "synthesize_node": "### Section\nA concise synthesis for this part of the topic.",
            "final_synthesize": "# Machine Learning\n\nA concise final report for the topic.",
            "student_question": "What concrete example best explains this idea?",
            "teacher_intervene": "Define the concept more precisely before moving to the example.",
            "generate_teaching_note": "# Teaching Note\n\n- Clarify the mechanism.\n- Add one concrete example.",
            "default": "Mock response",
        }
    )


@pytest_asyncio.fixture
async def client(
    fake_store: InMemoryStore,
    mock_llm: MockLLM,
    monkeypatch: pytest.MonkeyPatch,
) -> AsyncIterator[AsyncClient]:
    async def override_get_db() -> AsyncIterator[FakeAsyncSession]:
        session = FakeAsyncSession(fake_store)
        try:
            yield session
        finally:
            await session.close()

    def fail_delay(*args: Any, **kwargs: Any) -> None:
        raise RuntimeError("Celery broker unavailable during tests")

    app.dependency_overrides[get_db] = override_get_db
    monkeypatch.setattr(tasks, "AsyncSessionLocal", FakeSessionFactory(fake_store))
    monkeypatch.setattr(tasks, "get_llm", lambda config=None: mock_llm)
    monkeypatch.setattr(feynman, "get_llm", lambda config=None: mock_llm)
    monkeypatch.setattr(llm_core, "get_llm", lambda config=None: mock_llm)
    monkeypatch.setattr(tasks.run_research_agent, "delay", fail_delay)
    monkeypatch.setattr(tasks.process_feishu_action, "delay", fail_delay)
    monkeypatch.setattr(settings, "JWT_SECRET", "test-secret-with-recommended-length-1234567890")
    monkeypatch.setattr(settings, "FEISHU_VERIFY_TOKEN", "test-feishu-verify-token")
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "test-api-key")

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as async_client:
        yield async_client

    app.dependency_overrides.clear()
