import json

import pytest

from app.agents.research_agent import build_research_graph
from app.agents.shared_state import checkpoint_config
from tests.mocks.mock_llm import MockLLM, MockMCPClient


@pytest.mark.asyncio
async def test_research_graph_produces_report_and_vector_id() -> None:
    graph = build_research_graph(
        llm=MockLLM(
            {
                "generate_plan": json.dumps(
                    {
                        "nodes": [
                            {"id": "n1", "title": "Basics", "level": "foundation", "deps": []},
                            {"id": "n2", "title": "Applications", "level": "application", "deps": ["n1"]},
                        ]
                    }
                ),
                "synthesize_node": "A concise section.",
                "final_synthesize": "# Final Report\n\nA concise section.",
            }
        ),
        mcp_client=MockMCPClient(
            {
                "kb.check_knowledge_empty": True,
                "search.web_search": [{"title": "Source", "url": "https://example.com", "snippet": "Snippet"}],
                "kb.store_knowledge": "vec-1",
            }
        ),
    )

    result = await graph.ainvoke(
        {
            "user_id": "u1",
            "session_id": "s1",
            "thread_id": "t1",
            "topic": "Machine Learning",
            "is_cold_start": False,
            "research_plan": [],
            "current_node_index": 0,
            "search_results": {},
            "researcher_outputs": {},
            "final_report": "",
            "stored_vector_ids": [],
            "error": None,
            "progress_pct": 0,
        },
        config=checkpoint_config("t1"),
    )

    assert result["final_report"].startswith("# Final Report")
    assert result["stored_vector_ids"] == ["vec-1"]
