import pytest
from langgraph.types import Command

from app.agents.feynman_agent import build_feynman_graph
from app.agents.shared_state import checkpoint_config
from app.core.runtime_state import feynman_state_key, load_json
from tests.mocks.mock_llm import MockLLM, MockMCPClient


@pytest.mark.asyncio
async def test_feynman_graph_resume_adds_agent_message() -> None:
    thread_id = "feynman-test-1"
    graph = build_feynman_graph(
        llm=MockLLM(
            {
                "student_question": "Can you give an example?",
                "teacher_intervene": "Tighten the definition first.",
            }
        ),
        mcp_client=MockMCPClient(
            {
                "kb.search_knowledge": [
                    {"content": "A clear reference explanation about the topic."},
                ]
            }
        ),
    )

    await graph.ainvoke(
        {
            "user_id": "u1",
            "thread_id": thread_id,
            "topic": "Entanglement",
            "knowledge_node_id": "node-1",
            "llm_config": {},
            "knowledge_context": "",
            "messages": [],
            "current_speaker": "student_agent",
            "dialog_depth": 0,
            "max_depth": 5,
            "last_user_explanation": "",
            "fact_check_triggered": False,
            "session_complete": False,
            "session_summary": None,
        },
        config=checkpoint_config(thread_id),
    )

    initial_state = await load_json(feynman_state_key(thread_id))
    assert initial_state is not None
    assert any(message["speaker"] == "student_agent" for message in initial_state["messages"])

    await graph.ainvoke(Command(resume="It means two particles stay correlated."), config=checkpoint_config(thread_id))

    state = await load_json(feynman_state_key(thread_id))
    assert state is not None
    assert any(message["speaker"] == "teacher_agent" for message in state["messages"])
    assert state["dialog_depth"] >= 1
