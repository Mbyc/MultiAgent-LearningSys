"""Bayesian Knowledge Tracing service."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.orm import BKTState
from app.models.schemas import BKTStateResponse


def _bayes_update(
    p_lt_prev: float,
    p_t: float,
    p_g: float,
    p_s: float,
    correct: bool,
) -> float:
    """Pure BKT posterior update."""
    if correct:
        p_obs = p_lt_prev * (1 - p_s) + (1 - p_lt_prev) * p_g
        if p_obs == 0:
            return p_lt_prev
        p_lt_given_obs = (p_lt_prev * (1 - p_s)) / p_obs
    else:
        p_obs = p_lt_prev * p_s + (1 - p_lt_prev) * (1 - p_g)
        if p_obs == 0:
            return p_lt_prev
        p_lt_given_obs = (p_lt_prev * p_s) / p_obs

    return p_lt_given_obs + (1 - p_lt_given_obs) * p_t


def _level_defaults(domain_level: str) -> dict[str, float]:
    presets = {
        "core": {"p_l0": 0.15, "p_t": 0.25},
        "foundation": {"p_l0": settings.BKT_DEFAULT_P_L0, "p_t": settings.BKT_DEFAULT_P_T},
        "application": {"p_l0": 0.05, "p_t": 0.35},
    }
    selected = presets.get(domain_level, presets["foundation"])
    return {
        "p_l0": selected["p_l0"],
        "p_t": selected["p_t"],
        "p_g": settings.BKT_DEFAULT_P_G,
        "p_s": settings.BKT_DEFAULT_P_S,
    }


def needs_review(state: BKTState, threshold: float | None = None) -> bool:
    target = threshold if threshold is not None else settings.BKT_MASTERY_THRESHOLD
    return state.p_lt < target


def serialize_bkt_state(state: BKTState) -> BKTStateResponse:
    return BKTStateResponse(
        knowledge_node_id=str(state.knowledge_node_id),
        p_lt=state.p_lt,
        p_l0=state.p_l0,
        p_t=state.p_t,
        p_g=state.p_g,
        p_s=state.p_s,
        interaction_count=state.interaction_count,
        last_interaction=state.last_interaction,
        needs_review=needs_review(state),
    )


async def initialize_bkt_state(
    user_id: str,
    knowledge_node_id: str,
    domain_level: str,
    db: AsyncSession,
) -> BKTState:
    """Create an initial BKT row if it does not exist yet."""
    user_uuid = UUID(user_id)
    node_uuid = UUID(knowledge_node_id)

    result = await db.execute(
        select(BKTState).where(
            BKTState.user_id == user_uuid,
            BKTState.knowledge_node_id == node_uuid,
        )
    )
    state = result.scalar_one_or_none()
    if state is not None:
        return state

    defaults = _level_defaults(domain_level)
    state = BKTState(
        user_id=user_uuid,
        knowledge_node_id=node_uuid,
        p_l0=defaults["p_l0"],
        p_t=defaults["p_t"],
        p_g=defaults["p_g"],
        p_s=defaults["p_s"],
        p_lt=defaults["p_l0"],
        interaction_count=0,
        version=0,
    )
    db.add(state)
    await db.commit()
    await db.refresh(state)
    return state


async def update_bkt(
    user_id: str,
    knowledge_node_id: str,
    score: float,
    db: AsyncSession,
) -> BKTState:
    """Update the posterior mastery probability from an evaluation score."""
    state = await get_bkt_state(user_id, knowledge_node_id, db)
    if state is None:
        state = await initialize_bkt_state(user_id, knowledge_node_id, "foundation", db)

    state.p_lt = _bayes_update(
        p_lt_prev=state.p_lt,
        p_t=state.p_t,
        p_g=state.p_g,
        p_s=state.p_s,
        correct=score >= 0.6,
    )
    state.interaction_count += 1
    state.last_interaction = datetime.now(UTC)
    state.version += 1
    await db.commit()
    await db.refresh(state)
    return state


async def get_bkt_state(user_id: str, knowledge_node_id: str, db: AsyncSession) -> BKTState | None:
    """Load the current BKT state for a user/node pair."""
    user_uuid = UUID(user_id)
    node_uuid = UUID(knowledge_node_id)
    result = await db.execute(
        select(BKTState).where(
            BKTState.user_id == user_uuid,
            BKTState.knowledge_node_id == node_uuid,
        )
    )
    return result.scalar_one_or_none()


async def check_needs_review(
    user_id: str,
    db: AsyncSession,
    threshold: float | None = None,
) -> list[str]:
    """Return the node ids that currently need review for a specific user."""
    user_uuid = UUID(user_id)
    target = threshold if threshold is not None else settings.BKT_MASTERY_THRESHOLD
    result = await db.execute(
        select(BKTState).where(BKTState.user_id == user_uuid, BKTState.p_lt < target)
    )
    return [str(state.knowledge_node_id) for state in result.scalars().all()]


async def check_needs_review_all_users(
    db: AsyncSession,
    threshold: float | None = None,
) -> list[tuple[str, str]]:
    """Return all user/node pairs under the review threshold."""
    target = threshold if threshold is not None else settings.BKT_MASTERY_THRESHOLD
    result = await db.execute(select(BKTState).where(BKTState.p_lt < target))
    return [(str(state.user_id), str(state.knowledge_node_id)) for state in result.scalars().all()]
