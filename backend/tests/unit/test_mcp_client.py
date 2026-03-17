import pytest

from app.core.mcp_client import MCPClient
from app.core.config import settings
from app.services import vector_service


@pytest.mark.asyncio
async def test_mcp_client_dispatches_to_local_servers(monkeypatch) -> None:
    vector_service._QDRANT_CLIENT = False
    vector_service._MEMORY_STORE.clear()
    monkeypatch.setattr(settings, "TAVILY_API_KEY", "")
    monkeypatch.setattr(settings, "FEISHU_APP_ID", "")
    monkeypatch.setattr(settings, "FEISHU_APP_SECRET", "")

    client = MCPClient()
    await client.initialize()

    empty_before = await client.call_tool("kb", "check_knowledge_empty", {"user_id": "u1"})
    vector_id = await client.call_tool(
        "kb",
        "store_knowledge",
        {
            "content": "Gradient descent updates model parameters.",
            "user_id": "u1",
            "metadata": {"topic": "ml"},
            "document_id": "doc-ml-1",
        },
    )
    empty_after = await client.call_tool("kb", "check_knowledge_empty", {"user_id": "u1"})
    search_results = await client.call_tool(
        "search",
        "web_search",
        {"query": "gradient descent", "num_results": 2},
    )
    message_id = await client.call_tool(
        "feishu",
        "send_feishu_card",
        {"feishu_user_id": "mock-user", "card_json": {"header": {"title": "Test"}}},
    )

    assert empty_before is True
    assert isinstance(vector_id, str) and vector_id
    assert empty_after is False
    assert len(search_results) == 2
    assert str(message_id).startswith("mock-message-")
