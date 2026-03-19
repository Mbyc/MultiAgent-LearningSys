"""Feynman dialogue agent state graph."""

from __future__ import annotations

import re
from datetime import UTC, datetime
from typing import Any

from langgraph.graph import END, StateGraph
from langgraph.types import interrupt

from app.agents.shared_state import FeynmanState
from app.agents.utils import call_llm_text
from app.core.checkpointer import get_checkpointer
from app.core.logging import observe_async_node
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


def _extract_keywords(topic: str, context: str) -> list[str]:
    keywords = [token.lower() for token in re.findall(r"[A-Za-z0-9]{3,}", f"{topic} {context}")]
    chinese_chunks = re.findall(r"[\u4e00-\u9fff]{2,8}", f"{topic} {context}")
    return list(dict.fromkeys([*keywords[:10], *chinese_chunks[:10]]))


def _needs_extra_help(topic: str, context: str, explanation: str) -> bool:
    normalized = explanation.lower().strip()
    if not normalized:
        return True

    uncertainty_markers = (
        "不知道",
        "不太清楚",
        "不确定",
        "可能",
        "大概",
        "maybe",
        "guess",
        "not sure",
        "i think",
    )
    if any(marker in normalized for marker in uncertainty_markers):
        return True

    if len(normalized) < 28:
        return True

    keywords = _extract_keywords(topic, context)
    if keywords and not any(keyword.lower() in normalized for keyword in keywords):
        return True

    return False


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
        updates = {
            "knowledge_context": context
            or f"当前知识库里还没有“{state['topic']}”的更多资料，请优先围绕基础概念来解释。",
        }
        await _persist_state({**state, **updates})
        return updates

    async def student_question(state: FeynmanState) -> dict[str, Any]:
        fallback = f"我们先从最基础的开始：你觉得“{state['topic']}”是什么？请用你自己的话给我讲讲。"
        question = await call_llm_text(
            llm=llm,
            prompt=(
                "你要扮演一个好奇的小学生，只能使用简体中文。\n"
                "请针对下面这个知识点提出一个开场问题，引导对方先解释概念本身。\n"
                "要求：语气自然、不要太学术、不超过两句话。\n\n"
                f"知识点：{state['topic']}\n"
                f"参考上下文：{state['knowledge_context']}"
            ),
            node_name="student_question",
            fallback=fallback,
        )
        messages = list(state["messages"]) + [_message("assistant", question, "student_agent")]
        updates = {
            "messages": messages,
            "current_speaker": "student_agent",
        }
        await _persist_state({**state, **updates})
        return updates

    async def wait_user_explanation(state: FeynmanState) -> dict[str, Any]:
        user_input = interrupt("awaiting_user_explanation")
        stripped = str(user_input).strip()
        messages = list(state["messages"])
        dialog_depth = state["dialog_depth"]

        if stripped:
            messages.append(_message("user", stripped, "user"))
            dialog_depth += 1

        session_complete = stripped.lower() in {"stop", "/end", "结束", "结束会话"}
        updates = {
            "messages": messages,
            "last_user_explanation": stripped,
            "current_speaker": "user",
            "dialog_depth": dialog_depth,
            "session_complete": session_complete or state["session_complete"],
        }
        await _persist_state({**state, **updates})
        return updates

    async def evaluate_explanation(state: FeynmanState) -> dict[str, Any]:
        fact_check_triggered = _needs_extra_help(
            state["topic"],
            state["knowledge_context"],
            state["last_user_explanation"],
        )
        updates = {"fact_check_triggered": fact_check_triggered}
        await _persist_state({**state, **updates})
        return updates

    async def teacher_intervene(state: FeynmanState) -> dict[str, Any]:
        if state["fact_check_triggered"]:
            fallback = (
                f"你已经抓到一点方向了，但解释还不够完整。请你先用“先发生什么、再发生什么、最后得到什么结果”的顺序，"
                f"重新解释一下“{state['topic']}”。"
            )
        else:
            fallback = (
                f"你的解释方向基本正确。接下来再补充一个关键点：为什么“{state['topic']}”能起作用？"
                "尽量说出因果关系。"
            )

        feedback = await call_llm_text(
            llm=llm,
            prompt=(
                "你要扮演一个严格但友好的中文导师。\n"
                "请根据用户刚才的解释，给出简短反馈，并在最后追加一个下一步追问。\n"
                "要求：\n"
                "1. 全部使用简体中文。\n"
                "2. 先指出回答里正确的一点或目前的方向。\n"
                "3. 再指出一个关键缺口、错误或需要补充的地方。\n"
                "4. 最后只问一个下一步问题，继续引导他讲清楚。\n"
                "5. 总长度控制在 4 句以内。\n\n"
                f"知识点：{state['topic']}\n"
                f"参考上下文：{state['knowledge_context']}\n"
                f"用户解释：{state['last_user_explanation']}\n"
                f"这次是否需要重点纠偏：{'是' if state['fact_check_triggered'] else '否'}"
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
        summary = f"围绕“{state['topic']}”的讲解练习已结束，共完成 {state['dialog_depth']} 轮。"
        updates = {"session_summary": summary, "session_complete": True}
        await _persist_state({**state, **updates})
        return updates

    graph = StateGraph(FeynmanState)
    graph.add_node("load_context", observe_async_node("feynman", "load_context", load_context))
    graph.add_node("student_question", observe_async_node("feynman", "student_question", student_question))
    graph.add_node(
        "wait_user_explanation",
        observe_async_node("feynman", "wait_user_explanation", wait_user_explanation),
    )
    graph.add_node(
        "evaluate_explanation",
        observe_async_node("feynman", "evaluate_explanation", evaluate_explanation),
    )
    graph.add_node(
        "teacher_intervene",
        observe_async_node("feynman", "teacher_intervene", teacher_intervene),
    )
    graph.add_node("check_depth", observe_async_node("feynman", "check_depth", check_depth))
    graph.add_node("trigger_summary", observe_async_node("feynman", "trigger_summary", trigger_summary))

    graph.set_entry_point("load_context")
    graph.add_edge("load_context", "student_question")
    graph.add_edge("student_question", "wait_user_explanation")
    graph.add_edge("wait_user_explanation", "evaluate_explanation")
    graph.add_edge("evaluate_explanation", "teacher_intervene")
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
