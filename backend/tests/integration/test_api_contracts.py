from __future__ import annotations

import asyncio
import hashlib
import json
import time
from datetime import UTC, datetime
from uuid import UUID, uuid4

from app.core.config import settings
from app.models.orm import BKTState, FeishuToken, KnowledgeNode, LearningSession, ReviewQueue, User
from app.workers import tasks


async def _login(client, email: str, password: str) -> tuple[dict, dict[str, str]]:
    register_response = await client.post("/auth/register", json={"email": email, "password": password})
    assert register_response.status_code == 201
    register_payload = register_response.json()

    login_response = await client.post("/auth/login", json={"email": email, "password": password})
    assert login_response.status_code == 200
    login_payload = login_response.json()
    headers = {"Authorization": f"Bearer {login_payload['access_token']}"}
    return register_payload, headers


def _signed_request(payload: dict) -> tuple[bytes, dict[str, str]]:
    body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    timestamp = str(int(time.time()))
    nonce = "nonce-test-001"
    signature = hashlib.sha256(
        f"{timestamp}{nonce}{settings.FEISHU_VERIFY_TOKEN}{body.decode('utf-8')}".encode("utf-8")
    ).hexdigest()
    headers = {
        "Content-Type": "application/json",
        "X-Lark-Request-Timestamp": timestamp,
        "X-Lark-Request-Nonce": nonce,
        "X-Lark-Signature": signature,
    }
    return body, headers


async def test_api_contracts_cover_core_endpoints(client) -> None:
    register_payload, headers = await _login(client, "contracts@example.com", "passw0rd123")

    assert set(register_payload) == {"access_token", "refresh_token", "token_type", "user"}
    assert set(register_payload["user"]) == {"id", "email"}

    refresh_response = await client.post(
        "/auth/refresh",
        json={"refresh_token": register_payload["refresh_token"]},
    )
    assert refresh_response.status_code == 200
    refresh_payload = refresh_response.json()
    assert set(refresh_payload) == {"access_token", "refresh_token", "token_type", "user"}

    research_start_response = await client.post(
        "/api/research/start",
        headers=headers,
        json={"topic": "Neural Networks"},
    )
    assert research_start_response.status_code == 202
    research_start_payload = research_start_response.json()
    assert set(research_start_payload) == {"session_id", "thread_id", "is_cold_start", "message"}

    session_id = research_start_payload["session_id"]
    research_status_payload = None
    for _ in range(5):
        research_status_response = await client.get(f"/api/research/{session_id}/status", headers=headers)
        assert research_status_response.status_code == 200
        research_status_payload = research_status_response.json()
        if research_status_payload["status"] == "completed":
            break
        await asyncio.sleep(0)

    assert research_status_payload is not None
    assert set(research_status_payload) == {
        "session_id",
        "status",
        "progress_pct",
        "current_node",
        "thread_id",
    }

    research_report_response = await client.get(f"/api/research/{session_id}/report", headers=headers)
    assert research_report_response.status_code == 200
    assert set(research_report_response.json()) == {
        "session_id",
        "topic",
        "final_report",
        "completed_at",
    }

    knowledge_map_response = await client.get("/api/knowledge/map", headers=headers)
    assert knowledge_map_response.status_code == 200
    knowledge_map = knowledge_map_response.json()
    assert set(knowledge_map) == {"nodes", "edges"}
    assert {"id", "title", "level", "mastery", "needs_review", "position", "parent_id"} <= set(
        knowledge_map["nodes"][0]
    )
    if knowledge_map["edges"]:
        assert {"id", "source", "target", "edge_type"} <= set(knowledge_map["edges"][0])

    node_id = knowledge_map["nodes"][0]["id"]
    feynman_start_response = await client.post(
        "/api/feynman/start",
        headers=headers,
        json={"knowledge_node_id": node_id},
    )
    assert feynman_start_response.status_code == 201
    assert set(feynman_start_response.json()) == {
        "thread_id",
        "topic",
        "knowledge_node_id",
        "opening_speaker",
        "opening_message",
        "dialog_depth",
    }

    thread_id = feynman_start_response.json()["thread_id"]
    feynman_message_response = await client.post(
        "/api/feynman/message",
        headers=headers,
        json={"thread_id": thread_id, "content": "It learns from data."},
    )
    assert feynman_message_response.status_code == 200
    assert set(feynman_message_response.json()) == {"speaker", "content", "dialog_depth"}

    feynman_end_response = await client.post(
        "/api/feynman/end",
        headers=headers,
        json={"thread_id": thread_id},
    )
    assert feynman_end_response.status_code == 200
    assert set(feynman_end_response.json()) == {"thread_id", "summary_id", "message"}

    evaluation_response = await client.get(f"/api/eval/bkt/{node_id}", headers=headers)
    assert evaluation_response.status_code == 200
    assert {
        "knowledge_node_id",
        "p_lt",
        "p_l0",
        "p_t",
        "p_g",
        "p_s",
        "interaction_count",
        "last_interaction",
        "needs_review",
    } == set(evaluation_response.json())

    settings_test_response = await client.post("/api/settings/test-llm", headers=headers)
    assert settings_test_response.status_code == 200
    assert set(settings_test_response.json()) == {
        "success",
        "model",
        "resolved_api_base",
        "message",
    }


async def test_feishu_webhook_verification_and_action_contract(client, fake_store) -> None:
    register_payload, headers = await _login(client, "feishu@example.com", "passw0rd123")

    user = fake_store.get(User, register_payload["user"]["id"])
    assert user is not None
    user.feishu_open_id = "ou_test_open_001"

    research_response = await client.post(
        "/api/research/start",
        headers=headers,
        json={"topic": "Linear Algebra"},
    )
    assert research_response.status_code == 202

    map_response = await client.get("/api/knowledge/map", headers=headers)
    node_id = map_response.json()["nodes"][0]["id"]

    challenge_body, challenge_headers = _signed_request(
        {"type": "url_verification", "challenge": "challenge-token-123"}
    )
    challenge_response = await client.post(
        "/webhooks/feishu",
        content=challenge_body,
        headers=challenge_headers,
    )
    assert challenge_response.status_code == 200
    assert challenge_response.json() == {"challenge": "challenge-token-123"}

    action_payload = {
        "event": {
            "action": {"value": {"type": "start_review", "knowledge_node_id": node_id}},
            "token": "card-token-001",
            "open_message_id": "msg-001",
            "operator": {"open_id": "ou_test_open_001"},
        }
    }
    action_body, action_headers = _signed_request(action_payload)
    action_response = await client.post(
        "/webhooks/feishu",
        content=action_body,
        headers=action_headers,
    )
    assert action_response.status_code == 200
    action_result = action_response.json()
    assert action_result["code"] == 0
    assert action_result["msg"] == "ok"
    assert action_result["card"]["header"]["title"]["content"] == "Processing"

    token_rows = fake_store.all(FeishuToken)
    assert any(row.token == "card-token-001" and row.used for row in token_rows)


async def test_review_scan_schedules_and_deduplicates_reminders(client, fake_store) -> None:
    user = User(
        email="reviewer@example.com",
        hashed_password="hashed",
        feishu_open_id="ou_review_001",
    )
    fake_store.add(user)

    session = LearningSession(
        id=uuid4(),
        user_id=user.id,
        topic="Probability",
        status="completed",
    )
    fake_store.add(session)

    node = KnowledgeNode(
        id=uuid4(),
        session_id=session.id,
        user_id=user.id,
        title="Bayes Theorem",
        level="foundation",
        parent_id=None,
        node_metadata={},
    )
    fake_store.add(node)

    fake_store.add(
        BKTState(
            id=uuid4(),
            user_id=user.id,
            knowledge_node_id=node.id,
            p_l0=0.1,
            p_t=0.3,
            p_g=0.2,
            p_s=0.1,
            p_lt=0.2,
            interaction_count=2,
            last_interaction=datetime.now(UTC),
            version=1,
        )
    )

    first_run = await tasks.execute_review_scan()
    assert first_run == {"scheduled": 1, "notified": 1}

    queue_rows = fake_store.all(ReviewQueue)
    assert len(queue_rows) == 1
    assert queue_rows[0].user_id == UUID(str(user.id))
    assert queue_rows[0].knowledge_node_id == UUID(str(node.id))
    assert queue_rows[0].status == "notified"

    second_run = await tasks.execute_review_scan()
    assert second_run == {"scheduled": 0, "notified": 0}


async def test_delete_knowledge_node_removes_descendants_and_review_state(client, fake_store) -> None:
    register_payload, headers = await _login(client, "delete-node@example.com", "passw0rd123")
    user_id = UUID(register_payload["user"]["id"])

    session = LearningSession(id=uuid4(), user_id=user_id, topic="Delete Topic", status="completed")
    fake_store.add(session)

    root = KnowledgeNode(
        id=uuid4(),
        session_id=session.id,
        user_id=user_id,
        title="Root Node",
        level="foundation",
        parent_id=None,
        node_metadata={},
    )
    child = KnowledgeNode(
        id=uuid4(),
        session_id=session.id,
        user_id=user_id,
        title="Child Node",
        level="application",
        parent_id=str(root.id),
        node_metadata={},
    )
    fake_store.add(root)
    fake_store.add(child)
    fake_store.add(
        BKTState(
            id=uuid4(),
            user_id=user_id,
            knowledge_node_id=root.id,
            p_lt=0.2,
        )
    )
    fake_store.add(
        BKTState(
            id=uuid4(),
            user_id=user_id,
            knowledge_node_id=child.id,
            p_lt=0.3,
        )
    )
    fake_store.add(
        ReviewQueue(
            id=uuid4(),
            user_id=user_id,
            knowledge_node_id=child.id,
            scheduled_at=datetime.now(UTC),
            status="pending",
        )
    )

    response = await client.delete(f"/api/knowledge/nodes/{root.id}", headers=headers)
    assert response.status_code == 200
    assert response.json()["message"].startswith("已删除 2 个知识节点")
    assert fake_store.get(KnowledgeNode, root.id) is None
    assert fake_store.get(KnowledgeNode, child.id) is None
    assert not any(state.knowledge_node_id in {root.id, child.id} for state in fake_store.all(BKTState))
    assert not any(item.knowledge_node_id == child.id for item in fake_store.all(ReviewQueue))


async def test_knowledge_node_detail_returns_lightweight_preview(client, fake_store) -> None:
    register_payload, headers = await _login(client, "node-preview@example.com", "passw0rd123")
    user_id = UUID(register_payload["user"]["id"])

    session = LearningSession(id=uuid4(), user_id=user_id, topic="Preview Topic", status="completed")
    fake_store.add(session)

    long_summary = "# 标题\n\n" + ("这是一个很长的节点摘要。 " * 120)
    node = KnowledgeNode(
        id=uuid4(),
        session_id=session.id,
        user_id=user_id,
        title="Preview Node",
        level="foundation",
        parent_id=None,
        node_metadata={
            "summary": long_summary,
            "topic": "Preview Topic",
            "deps": ["a", "b", "c", "d", "e"],
        },
    )
    fake_store.add(node)

    response = await client.get(f"/api/knowledge/nodes/{node.id}", headers=headers)
    assert response.status_code == 200
    payload = response.json()
    assert len(payload["summary"]) < len(long_summary)
    assert "summary" not in payload["metadata"]
    assert payload["metadata"]["topic"] == "Preview Topic"

    full_response = await client.get(f"/api/knowledge/nodes/{node.id}/full", headers=headers)
    assert full_response.status_code == 200
    full_payload = full_response.json()
    assert full_payload["summary"] == long_summary
    assert full_payload["metadata"]["topic"] == "Preview Topic"
