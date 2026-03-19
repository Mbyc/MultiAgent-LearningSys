"""Evaluation agent and BKT graph."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from langgraph.graph import END, StateGraph
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.shared_state import EvalState
from app.agents.utils import normalize_score, split_sentences
from app.core.config import settings
from app.core.logging import observe_async_node
from app.core.mcp_client import get_mcp_client
from app.core.runtime_state import publish
from app.models.orm import KnowledgeNode, ReviewQueue, User
from app.services.bkt_service import serialize_bkt_state, update_bkt
from app.services.feishu_service import build_review_reminder_card


def _keyword_overlap(explanation: str, references: list[dict[str, Any]]) -> float:
    explanation_tokens = {token.lower() for token in explanation.split() if len(token) > 3}
    if not explanation_tokens:
        return 0.0
    reference_tokens: set[str] = set()
    for item in references:
        reference_tokens.update(
            token.lower() for token in str(item.get("content", "")).split() if len(token) > 3
        )
    if not reference_tokens:
        return 0.0
    return len(explanation_tokens & reference_tokens) / len(explanation_tokens)


def build_eval_graph(
    llm: Any = None,
    mcp_client: Any = None,
    db: AsyncSession | None = None,
):
    """Build the evaluation workflow graph."""
    mcp_client = mcp_client or get_mcp_client()

    async def load_references(state: EvalState) -> dict[str, Any]:
        reference_chunks = await mcp_client.call_tool(
            "kb",
            "search_knowledge",
            {
                "query": state["user_explanation"],
                "user_id": state["user_id"],
                "top_k": 10,
                "include_public": True,
            },
        )
        return {"reference_chunks": reference_chunks or []}

    async def score_factual(state: EvalState) -> dict[str, Any]:
        factual = normalize_score(0.3 + _keyword_overlap(state["user_explanation"], state["reference_chunks"]))
        scores = dict(state.get("scores", {}))
        scores["factual"] = factual
        return {"scores": scores}

    async def score_clarity(state: EvalState) -> dict[str, Any]:
        sentences = split_sentences(state["user_explanation"])
        avg_len = (
            sum(len(sentence.split()) for sentence in sentences) / max(len(sentences), 1)
            if sentences
            else 0.0
        )
        clarity = normalize_score(min(avg_len / 18.0, 1.0))
        scores = dict(state["scores"])
        scores["clarity"] = clarity
        return {"scores": scores}

    async def score_completeness(state: EvalState) -> dict[str, Any]:
        completeness = normalize_score(
            min(len(state["user_explanation"].split()) / 80.0, 1.0) * 0.6
            + min(len(state["reference_chunks"]) / 5.0, 1.0) * 0.4
        )
        scores = dict(state["scores"])
        scores["completeness"] = completeness
        return {"scores": scores}

    async def aggregate_score(state: EvalState) -> dict[str, Any]:
        aggregate = normalize_score(
            state["scores"].get("factual", 0.0) * 0.5
            + state["scores"].get("clarity", 0.0) * 0.2
            + state["scores"].get("completeness", 0.0) * 0.3
        )
        return {"aggregate_score": aggregate}

    async def update_bkt_node(state: EvalState) -> dict[str, Any]:
        if db is None:
            return {"updated_bkt": {}, "needs_review": False}
        updated_state = await update_bkt(
            user_id=state["user_id"],
            knowledge_node_id=state["knowledge_node_id"],
            score=state["aggregate_score"],
            db=db,
        )
        serialized = serialize_bkt_state(updated_state).model_dump()
        return {
            "updated_bkt": serialized,
            "needs_review": serialized["p_lt"] < settings.BKT_MASTERY_THRESHOLD,
        }

    def check_threshold(state: EvalState) -> str:
        return "trigger_review" if state["needs_review"] else "update_knowledge_map"

    async def trigger_review(state: EvalState) -> dict[str, Any]:
        if db is None:
            return {}

        existing = await db.execute(
            select(ReviewQueue).where(
                ReviewQueue.user_id == UUID(state["user_id"]),
                ReviewQueue.knowledge_node_id == UUID(state["knowledge_node_id"]),
                ReviewQueue.status == "pending",
            )
        )
        review_entry = existing.scalar_one_or_none()
        if review_entry is None:
            review_entry = ReviewQueue(
                user_id=UUID(state["user_id"]),
                knowledge_node_id=UUID(state["knowledge_node_id"]),
                scheduled_at=datetime.now(UTC),
                status="pending",
            )
            db.add(review_entry)
            await db.commit()

        user = await db.get(User, UUID(state["user_id"]))
        node = await db.get(KnowledgeNode, UUID(state["knowledge_node_id"]))
        feishu_identity = str(user.feishu_open_id or user.feishu_user_id or "") if user else ""
        if feishu_identity and node:
            await mcp_client.call_tool(
                "feishu",
                "send_feishu_card",
                {
                    "feishu_user_id": feishu_identity,
                    "card_json": build_review_reminder_card(
                        node_title=node.title,
                        p_lt=float(state["updated_bkt"].get("p_lt", 0.0)),
                        knowledge_node_id=str(node.id),
                    ),
                },
            )
        return {}

    async def update_knowledge_map(state: EvalState) -> dict[str, Any]:
        await publish(
            f"knowledge-map:{state['user_id']}",
            {
                "type": "knowledge_map_refresh",
                "user_id": state["user_id"],
                "knowledge_node_id": state["knowledge_node_id"],
                "needs_review": state["needs_review"],
            },
        )
        return {}

    graph = StateGraph(EvalState)
    graph.add_node("load_references", observe_async_node("evaluation", "load_references", load_references))
    graph.add_node("score_factual", observe_async_node("evaluation", "score_factual", score_factual))
    graph.add_node("score_clarity", observe_async_node("evaluation", "score_clarity", score_clarity))
    graph.add_node(
        "score_completeness",
        observe_async_node("evaluation", "score_completeness", score_completeness),
    )
    graph.add_node("aggregate_score", observe_async_node("evaluation", "aggregate_score", aggregate_score))
    graph.add_node("update_bkt", observe_async_node("evaluation", "update_bkt", update_bkt_node))
    graph.add_node("trigger_review", observe_async_node("evaluation", "trigger_review", trigger_review))
    graph.add_node(
        "update_knowledge_map",
        observe_async_node("evaluation", "update_knowledge_map", update_knowledge_map),
    )

    graph.set_entry_point("load_references")
    graph.add_edge("load_references", "score_factual")
    graph.add_edge("score_factual", "score_clarity")
    graph.add_edge("score_clarity", "score_completeness")
    graph.add_edge("score_completeness", "aggregate_score")
    graph.add_edge("aggregate_score", "update_bkt")
    graph.add_conditional_edges(
        "update_bkt",
        check_threshold,
        {
            "trigger_review": "trigger_review",
            "update_knowledge_map": "update_knowledge_map",
        },
    )
    graph.add_edge("trigger_review", "update_knowledge_map")
    graph.add_edge("update_knowledge_map", END)
    return graph.compile()
