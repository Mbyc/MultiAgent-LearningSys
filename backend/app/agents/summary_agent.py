"""Summary agent state graph."""

from __future__ import annotations

from hashlib import sha256
from typing import Any
from uuid import UUID

from langgraph.graph import END, StateGraph
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.shared_state import SummaryState
from app.agents.utils import call_llm_text, split_sentences
from app.core.logging import observe_async_node
from app.core.mcp_client import get_mcp_client
from app.models.orm import KnowledgeNode


def build_summary_graph(
    llm: Any = None,
    mcp_client: Any = None,
    db: AsyncSession | None = None,
):
    """Build the summary graph."""
    mcp_client = mcp_client or get_mcp_client()

    async def extract_key_insights(state: SummaryState) -> dict[str, Any]:
        collected: list[str] = []
        for message in state["messages"]:
            if message.get("speaker") != "user":
                continue
            for sentence in split_sentences(str(message.get("content", ""))):
                if sentence not in collected:
                    collected.append(sentence)
                if len(collected) >= 3:
                    break
            if len(collected) >= 3:
                break
        if not collected:
            collected = [f"关于 {state['topic']} 的关键解释。"]
        return {"key_insights": collected}

    async def generate_teaching_note(state: SummaryState) -> dict[str, Any]:
        fallback = (
            f"# {state['topic']}\n\n"
            "## 关键收获\n"
            + "\n".join(f"- {item}" for item in state["key_insights"])
            + "\n\n## 下一步建议\n回顾薄弱点，再用自己的例子重新讲一遍。"
        )
        teaching_note = await call_llm_text(
            llm=llm,
            prompt=(
                f"请基于这些要点，为主题“{state['topic']}”生成一份简洁的中文教学笔记："
                f"{state['key_insights']}"
            ),
            node_name="generate_teaching_note",
            fallback=fallback,
        )
        return {"teaching_note": teaching_note}

    async def store_summary(state: SummaryState) -> dict[str, Any]:
        document_id = sha256(state["teaching_note"].encode("utf-8")).hexdigest()
        vector_id = await mcp_client.call_tool(
            "kb",
            "store_knowledge",
            {
                "content": state["teaching_note"],
                "user_id": state["user_id"],
                "metadata": {
                    "thread_id": state["thread_id"],
                    "knowledge_node_id": state["knowledge_node_id"],
                    "topic": state["topic"],
                    "chunk_type": "summary",
                },
                "document_id": document_id,
            },
        )
        return {"stored_vector_ids": [str(vector_id)]}

    async def update_knowledge_node(state: SummaryState) -> dict[str, Any]:
        if db is None:
            return {}
        node = await db.get(KnowledgeNode, UUID(state["knowledge_node_id"]))
        if node is None:
            return {}
        metadata = dict(node.node_metadata or {})
        metadata["summary"] = state["teaching_note"]
        node.node_metadata = metadata
        await db.commit()
        return {}

    graph = StateGraph(SummaryState)
    graph.add_node(
        "extract_key_insights",
        observe_async_node("summary", "extract_key_insights", extract_key_insights),
    )
    graph.add_node(
        "generate_teaching_note",
        observe_async_node("summary", "generate_teaching_note", generate_teaching_note),
    )
    graph.add_node("store_summary", observe_async_node("summary", "store_summary", store_summary))
    graph.add_node(
        "update_knowledge_node",
        observe_async_node("summary", "update_knowledge_node", update_knowledge_node),
    )

    graph.set_entry_point("extract_key_insights")
    graph.add_edge("extract_key_insights", "generate_teaching_note")
    graph.add_edge("generate_teaching_note", "store_summary")
    graph.add_edge("store_summary", "update_knowledge_node")
    graph.add_edge("update_knowledge_node", END)
    return graph.compile()
