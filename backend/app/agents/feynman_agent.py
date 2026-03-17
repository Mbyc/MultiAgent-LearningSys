"""Feynman dialogue agent state graph."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from langgraph.graph import END, StateGraph
from langgraph.types import interrupt

from app.agents.shared_state import FeynmanState
from app.agents.utils import call_llm_text, split_sentences
from app.core.checkpointer import get_checkpointer
from app.core.mcp_client import get_mcp_client
from app.core.runtime_state import feynman_state_key, store_json


async def _persist_state(state: dict[str, Any]) -> None:
    await store_json(feynman_state_key(str(state["thread_id"])), state)


def _message(role: str, content: str, speaker: str) -> dict[str, str]:
    return {
        "role": role,
        "content": content,
        "speaker": speaker,
        "timestamp": datetime.now(UTC).isoformat(),
    }


def build_feynman_graph(llm: Any = None, mcp_client: Any = None):
    """Build the Feynman conversation graph."""
    mcp_client = mcp_client or get_mcp_client()

    async def load_context(state: FeynmanState) -> dict[str, Any]:
        results = await mcp_client.call_tool(
            "kb",
            "search_knowledge",
            {
                "query": state["topic"],
                "user_id": state["user_id"],
                "top_k": 5,
                "include_public": True,
            },
        )
        context = "\n\n".join(item.get("content", "") for item in results if item.get("content"))
        updates = {"knowledge_context": context or f"No prior knowledge found for {state['topic']}."}
        await _persist_state({**state, **updates})
        return updates

    async def wait_user_explanation(state: FeynmanState) -> dict[str, Any]:
        user_input = interrupt("Awaiting user explanation")
        stripped = str(user_input).strip()
        messages = list(state["messages"])
        if stripped:
            messages.append(_message("user", stripped, "user"))
        session_complete = stripped.lower() in {"stop", "/end", "结束"}
        updates = {
            "messages": messages,
            "last_user_explanation": stripped,
            "current_speaker": "user",
            "session_complete": session_complete or state["session_complete"],
        }
        await _persist_state({**state, **updates})
        return updates

    async def student_question(state: FeynmanState) -> dict[str, Any]:
        explanation = state["last_user_explanation"]
        fallback = (
            "Can you explain that again with one concrete example and mention which part you "
            "still feel uncertain about?"
        )
        question = await call_llm_text(
            llm=llm,
            prompt=(
                f"Context:\n{state['knowledge_context']}\n\n"
                f"User explanation:\n{explanation}\n\n"
                "Ask one short follow-up question like a curious student."
            ),
            node_name="student_question",
            fallback=fallback,
        )
        messages = list(state["messages"]) + [_message("assistant", question, "student_agent")]
        updates = {
            "messages": messages,
            "current_speaker": "student_agent",
            "dialog_depth": state["dialog_depth"] + 1,
        }
        await _persist_state({**state, **updates})
        return updates

    async def evaluate_explanation(state: FeynmanState) -> dict[str, Any]:
        explanation = state["last_user_explanation"].lower()
        context = state["knowledge_context"].lower()
        unsure_markers = ("不知道", "不确定", "maybe", "guess", "not sure")
        too_short = len(split_sentences(explanation)) <= 1 and len(explanation) < 40
        missing_overlap = bool(context) and not any(token in context for token in explanation.split()[:5])
        fact_check_triggered = too_short or missing_overlap or any(marker in explanation for marker in unsure_markers)
        updates = {"fact_check_triggered": fact_check_triggered}
        await _persist_state({**state, **updates})
        return updates

    def after_evaluation(state: FeynmanState) -> str:
        return "teacher_intervene" if state["fact_check_triggered"] else "check_depth"

    async def teacher_intervene(state: FeynmanState) -> dict[str, Any]:
        fallback = (
            "Focus on the causal chain and define the main concept precisely before moving to "
            "the example."
        )
        feedback = await call_llm_text(
            llm=llm,
            prompt=(
                f"Reference context:\n{state['knowledge_context']}\n\n"
                f"User explanation:\n{state['last_user_explanation']}\n\n"
                "Give a short teacher-style correction."
            ),
            node_name="teacher_intervene",
            fallback=fallback,
        )
        messages = list(state["messages"]) + [_message("assistant", feedback, "teacher_agent")]
        updates = {"messages": messages, "current_speaker": "teacher_agent"}
        await _persist_state({**state, **updates})
        return updates

    async def check_depth(state: FeynmanState) -> dict[str, Any]:
        session_complete = state["session_complete"] or state["dialog_depth"] >= state["max_depth"]
        updates = {"session_complete": session_complete}
        await _persist_state({**state, **updates})
        return updates

    def after_depth(state: FeynmanState) -> str:
        return "trigger_summary" if state["session_complete"] else "wait_user_explanation"

    async def trigger_summary(state: FeynmanState) -> dict[str, Any]:
        summary = (
            f"Session on {state['topic']} completed after {state['dialog_depth']} turns. "
            "A summary can now be generated."
        )
        updates = {"session_summary": summary, "session_complete": True}
        await _persist_state({**state, **updates})
        return updates

    graph = StateGraph(FeynmanState)
    graph.add_node("load_context", load_context)
    graph.add_node("wait_user_explanation", wait_user_explanation)
    graph.add_node("student_question", student_question)
    graph.add_node("evaluate_explanation", evaluate_explanation)
    graph.add_node("teacher_intervene", teacher_intervene)
    graph.add_node("check_depth", check_depth)
    graph.add_node("trigger_summary", trigger_summary)

    graph.set_entry_point("load_context")
    graph.add_edge("load_context", "wait_user_explanation")
    graph.add_edge("wait_user_explanation", "student_question")
    graph.add_edge("student_question", "evaluate_explanation")
    graph.add_conditional_edges(
        "evaluate_explanation",
        after_evaluation,
        {
            "teacher_intervene": "teacher_intervene",
            "check_depth": "check_depth",
        },
    )
    graph.add_edge("teacher_intervene", "check_depth")
    graph.add_conditional_edges(
        "check_depth",
        after_depth,
        {
            "wait_user_explanation": "wait_user_explanation",
            "trigger_summary": "trigger_summary",
        },
    )
    graph.add_edge("trigger_summary", END)
    return graph.compile(checkpointer=get_checkpointer())
