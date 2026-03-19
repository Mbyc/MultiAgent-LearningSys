"""Research agent state graph."""

from __future__ import annotations

import json
from hashlib import sha256
from typing import Any

from langgraph.graph import END, StateGraph

from app.agents.shared_state import ResearchState
from app.agents.utils import call_llm_text, coerce_json_object
from app.core.checkpointer import get_checkpointer
from app.core.logging import observe_async_node
from app.core.mcp_client import get_mcp_client
from app.core.runtime_state import publish, research_status_key, store_json


def _default_plan(topic: str) -> list[dict[str, Any]]:
    return [
        {"id": "foundation", "title": f"{topic} 基础概念", "level": "foundation", "deps": []},
        {
            "id": "mechanics",
            "title": f"{topic} 核心机制",
            "level": "core",
            "deps": ["foundation"],
        },
        {
            "id": "applications",
            "title": f"{topic} 应用场景与常见陷阱",
            "level": "application",
            "deps": ["mechanics"],
        },
    ]


def _current_plan_node(state: ResearchState) -> dict[str, Any]:
    return state["research_plan"][state["current_node_index"]]


async def _emit_progress(
    state: ResearchState,
    status: str,
    progress_pct: int,
    current_node: str | None = None,
) -> None:
    payload = {
        "session_id": state["session_id"],
        "thread_id": state["thread_id"],
        "status": status,
        "progress_pct": progress_pct,
        "current_node": current_node,
    }
    await store_json(research_status_key(state["session_id"]), payload)
    await publish(f"progress:{state['session_id']}", payload)


def build_research_graph(llm: Any = None, mcp_client: Any = None):
    """Build the research workflow graph."""
    mcp_client = mcp_client or get_mcp_client()

    async def check_cold_start(state: ResearchState) -> dict[str, Any]:
        is_cold_start = bool(
            await mcp_client.call_tool(
                "kb",
                "check_knowledge_empty",
                {"user_id": state["user_id"]},
            )
        )
        await _emit_progress(state, "running", 5, "check_cold_start")
        return {"is_cold_start": is_cold_start, "progress_pct": 5}

    def after_cold_start(state: ResearchState) -> str:
        return "cold_start_notify" if state["is_cold_start"] else "generate_plan"

    async def cold_start_notify(state: ResearchState) -> dict[str, Any]:
        await _emit_progress(state, "running", 10, "cold_start_notify")
        await publish(
          f"progress:{state['session_id']}",
          {
              "session_id": state["session_id"],
              "thread_id": state["thread_id"],
              "status": "running",
              "progress_pct": 10,
              "current_node": "cold_start_notify",
              "message": "知识库为空，当前从冷启动开始。",
          },
        )
        return {"progress_pct": 10}

    async def generate_plan(state: ResearchState) -> dict[str, Any]:
        fallback_plan = _default_plan(state["topic"])
        prompt = (
            "请输出一个精简的 JSON 对象，包含 `nodes` 字段，用于表示研究 DAG。\n"
            "每个节点包含 `id`、`title`、`level`、`deps`。\n"
            "其中 `level` 只能是 `foundation`、`core`、`application`。\n"
            f"主题：{state['topic']}\n"
            f"兜底结构：{json.dumps({'nodes': fallback_plan}, ensure_ascii=False)}\n"
            "输出语言优先使用简体中文。"
        )
        raw_plan = await call_llm_text(
            llm=llm,
            prompt=prompt,
            node_name="generate_plan",
            fallback=json.dumps({"nodes": fallback_plan}, ensure_ascii=False),
        )
        parsed = coerce_json_object(raw_plan, {"nodes": fallback_plan})
        plan = parsed.get("nodes", fallback_plan)
        if not isinstance(plan, list) or not plan:
            plan = fallback_plan
        await _emit_progress(state, "running", 15, "generate_plan")
        return {"research_plan": plan, "current_node_index": 0, "progress_pct": 15}

    async def map_researchers(state: ResearchState) -> dict[str, Any]:
        await _emit_progress(state, "running", 20, "map_researchers")
        return {"progress_pct": 20}

    async def execute_node(state: ResearchState) -> dict[str, Any]:
        node = _current_plan_node(state)
        await _emit_progress(state, "running", state["progress_pct"], node["title"])
        return {}

    async def search_gap_fill(state: ResearchState) -> dict[str, Any]:
        node = _current_plan_node(state)
        results = await mcp_client.call_tool(
            "search",
            "web_search",
            {
                "query": f"{state['topic']} {node['title']}",
                "num_results": 3,
            },
        )
        search_results = dict(state["search_results"])
        search_results[node["id"]] = results or []
        await _emit_progress(state, "running", max(state["progress_pct"], 30), node["title"])
        return {"search_results": search_results, "progress_pct": max(state["progress_pct"], 30)}

    async def synthesize_node(state: ResearchState) -> dict[str, Any]:
        node = _current_plan_node(state)
        results = state["search_results"].get(node["id"], [])
        source_lines = "\n".join(
            f"- {item.get('title', '')}: {item.get('snippet', '')}" for item in results
        )
        fallback = (
            f"### {node['title']}\n"
            f"这是关于“{state['topic']}”该子主题的研究摘要。\n"
            f"参考来源：\n{source_lines or '- 暂无可用外部来源。'}"
        )
        content = await call_llm_text(
            llm=llm,
            prompt=(
                f"请为主题“{state['topic']}”中的节点“{node['title']}”撰写一段简洁的 Markdown 内容。\n"
                f"尽量使用简体中文，并基于以下来源整理：\n{source_lines}"
            ),
            node_name="synthesize_node",
            fallback=fallback,
        )
        researcher_outputs = dict(state["researcher_outputs"])
        researcher_outputs[node["id"]] = content
        next_index = state["current_node_index"] + 1
        total_nodes = max(len(state["research_plan"]), 1)
        progress_pct = min(80, 30 + int(next_index / total_nodes * 50))
        await _emit_progress(state, "running", progress_pct, node["title"])
        return {
            "researcher_outputs": researcher_outputs,
            "current_node_index": next_index,
            "progress_pct": progress_pct,
        }

    def check_more_nodes(state: ResearchState) -> str:
        return "execute_node" if state["current_node_index"] < len(state["research_plan"]) else "final_synthesize"

    async def final_synthesize(state: ResearchState) -> dict[str, Any]:
        sections = [
            state["researcher_outputs"][node["id"]]
            for node in state["research_plan"]
            if node["id"] in state["researcher_outputs"]
        ]
        fallback_report = f"# {state['topic']}\n\n" + "\n\n".join(sections)
        final_report = await call_llm_text(
            llm=llm,
            prompt=(
                f"请将下面这些研究片段整合成一份关于“{state['topic']}”的完整 Markdown 报告。\n"
                "输出语言优先使用简体中文。\n\n"
                f"{fallback_report}"
            ),
            node_name="final_synthesize",
            fallback=fallback_report,
        )
        await _emit_progress(state, "running", 85, "final_synthesize")
        return {"final_report": final_report, "progress_pct": 85}

    async def store_to_vector_db(state: ResearchState) -> dict[str, Any]:
        document_id = sha256(state["final_report"].encode("utf-8")).hexdigest()
        vector_id = await mcp_client.call_tool(
            "kb",
            "store_knowledge",
            {
                "content": state["final_report"],
                "user_id": state["user_id"],
                "metadata": {
                    "session_id": state["session_id"],
                    "thread_id": state["thread_id"],
                    "topic": state["topic"],
                    "chunk_type": "research_report",
                },
                "document_id": document_id,
            },
        )
        await _emit_progress(state, "running", 95, "store_to_vector_db")
        return {"stored_vector_ids": [str(vector_id)], "progress_pct": 95}

    async def wait_index_ready(state: ResearchState) -> dict[str, Any]:
        await _emit_progress(state, "running", 97, "wait_index_ready")
        return {"progress_pct": 97}

    async def notify_complete(state: ResearchState) -> dict[str, Any]:
        await _emit_progress(state, "completed", 100, "notify_complete")
        return {"progress_pct": 100}

    graph = StateGraph(ResearchState)
    graph.add_node("check_cold_start", observe_async_node("research", "check_cold_start", check_cold_start))
    graph.add_node("cold_start_notify", observe_async_node("research", "cold_start_notify", cold_start_notify))
    graph.add_node("generate_plan", observe_async_node("research", "generate_plan", generate_plan))
    graph.add_node("map_researchers", observe_async_node("research", "map_researchers", map_researchers))
    graph.add_node("execute_node", observe_async_node("research", "execute_node", execute_node))
    graph.add_node("search_gap_fill", observe_async_node("research", "search_gap_fill", search_gap_fill))
    graph.add_node("synthesize_node", observe_async_node("research", "synthesize_node", synthesize_node))
    graph.add_node("final_synthesize", observe_async_node("research", "final_synthesize", final_synthesize))
    graph.add_node("store_to_vector_db", observe_async_node("research", "store_to_vector_db", store_to_vector_db))
    graph.add_node("wait_index_ready", observe_async_node("research", "wait_index_ready", wait_index_ready))
    graph.add_node("notify_complete", observe_async_node("research", "notify_complete", notify_complete))

    graph.set_entry_point("check_cold_start")
    graph.add_conditional_edges(
        "check_cold_start",
        after_cold_start,
        {
            "cold_start_notify": "cold_start_notify",
            "generate_plan": "generate_plan",
        },
    )
    graph.add_edge("cold_start_notify", "generate_plan")
    graph.add_edge("generate_plan", "map_researchers")
    graph.add_edge("map_researchers", "execute_node")
    graph.add_edge("execute_node", "search_gap_fill")
    graph.add_edge("search_gap_fill", "synthesize_node")
    graph.add_conditional_edges(
        "synthesize_node",
        check_more_nodes,
        {
            "execute_node": "execute_node",
            "final_synthesize": "final_synthesize",
        },
    )
    graph.add_edge("final_synthesize", "store_to_vector_db")
    graph.add_edge("store_to_vector_db", "wait_index_ready")
    graph.add_edge("wait_index_ready", "notify_complete")
    graph.add_edge("notify_complete", END)
    return graph.compile(checkpointer=get_checkpointer())
