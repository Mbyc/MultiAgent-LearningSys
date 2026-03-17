import pytest

from app.agents.eval_agent import build_eval_graph
from tests.mocks.mock_llm import MockMCPClient


@pytest.mark.asyncio
async def test_eval_graph_scores_without_database() -> None:
    graph = build_eval_graph(
        mcp_client=MockMCPClient(
            {
                "kb.search_knowledge": [
                    {"content": "Neural networks optimize weights using gradient descent."},
                    {"content": "Backpropagation computes gradients efficiently."},
                ]
            }
        )
    )

    result = await graph.ainvoke(
        {
            "user_id": "u1",
            "thread_id": "eval-1",
            "knowledge_node_id": "node-1",
            "user_explanation": "Neural networks use gradient descent and backpropagation.",
            "reference_chunks": [],
            "scores": {},
            "aggregate_score": 0.0,
            "updated_bkt": {},
            "needs_review": False,
        }
    )

    assert 0.0 <= result["scores"]["factual"] <= 1.0
    assert 0.0 <= result["aggregate_score"] <= 1.0
