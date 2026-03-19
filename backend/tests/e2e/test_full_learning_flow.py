from __future__ import annotations

import asyncio

from app.models.orm import User


async def _register_and_login(client, email: str, password: str) -> tuple[dict, dict[str, str]]:
    register_response = await client.post(
        "/auth/register",
        json={"email": email, "password": password},
    )
    assert register_response.status_code == 201

    login_response = await client.post(
        "/auth/login",
        json={"email": email, "password": password},
    )
    assert login_response.status_code == 200
    payload = login_response.json()
    headers = {"Authorization": f"Bearer {payload['access_token']}"}
    return payload, headers


async def test_full_learning_flow(client, fake_store) -> None:
    auth_payload, headers = await _register_and_login(
        client,
        email="learner@example.com",
        password="passw0rd123",
    )

    user = fake_store.get(User, auth_payload["user"]["id"])
    assert user is not None
    user.feishu_user_id = "u_test_feishu_001"

    research_response = await client.post(
        "/api/research/start",
        headers=headers,
        json={"topic": "Machine Learning"},
    )
    assert research_response.status_code == 202
    research_payload = research_response.json()
    session_id = research_payload["session_id"]
    assert research_payload["thread_id"]
    assert research_payload["is_cold_start"] is True

    status_payload = None
    for _ in range(5):
        status_response = await client.get(f"/api/research/{session_id}/status", headers=headers)
        assert status_response.status_code == 200
        status_payload = status_response.json()
        if status_payload["status"] == "completed":
            break
        await asyncio.sleep(0)

    assert status_payload is not None
    assert status_payload["status"] == "completed"
    assert status_payload["progress_pct"] == 100

    report_response = await client.get(f"/api/research/{session_id}/report", headers=headers)
    assert report_response.status_code == 200
    report_payload = report_response.json()
    assert report_payload["topic"] == "Machine Learning"
    assert report_payload["final_report"].startswith("# Machine Learning")

    map_response = await client.get("/api/knowledge/map", headers=headers)
    assert map_response.status_code == 200
    knowledge_map = map_response.json()
    assert len(knowledge_map["nodes"]) >= 3
    assert len(knowledge_map["edges"]) >= 2

    knowledge_node_id = knowledge_map["nodes"][0]["id"]
    feynman_start_response = await client.post(
        "/api/feynman/start",
        headers=headers,
        json={"knowledge_node_id": knowledge_node_id},
    )
    assert feynman_start_response.status_code == 201
    feynman_start_payload = feynman_start_response.json()
    thread_id = feynman_start_payload["thread_id"]
    assert feynman_start_payload["knowledge_node_id"] == knowledge_node_id
    assert feynman_start_payload["opening_speaker"] == "student_agent"
    assert feynman_start_payload["opening_message"]

    for explanation in (
        "It is a model.",
        "Maybe it updates weights somehow.",
        "I am not sure how gradient descent actually works.",
    ):
        message_response = await client.post(
            "/api/feynman/message",
            headers=headers,
            json={"thread_id": thread_id, "content": explanation},
        )
        assert message_response.status_code == 200
        message_payload = message_response.json()
        assert message_payload["speaker"] in {"student_agent", "teacher_agent"}
        assert message_payload["content"]
        assert message_payload["dialog_depth"] >= 1

    end_response = await client.post(
        "/api/feynman/end",
        headers=headers,
        json={"thread_id": thread_id},
    )
    assert end_response.status_code == 200
    end_payload = end_response.json()
    assert end_payload["thread_id"] == thread_id
    assert end_payload["summary_id"]

    bkt_response = await client.get(f"/api/eval/bkt/{knowledge_node_id}", headers=headers)
    assert bkt_response.status_code == 200
    bkt_payload = bkt_response.json()
    assert bkt_payload["knowledge_node_id"] == knowledge_node_id
    assert 0.0 <= bkt_payload["p_lt"] <= 1.0

    review_response = await client.get("/api/knowledge/review-queue", headers=headers)
    assert review_response.status_code == 200
    review_payload = review_response.json()
    assert any(item["knowledge_node_id"] == knowledge_node_id for item in review_payload["items"])
