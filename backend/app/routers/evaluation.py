"""Evaluation routes."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import CurrentUser
from app.models.schemas import BKTStateResponse
from app.services.bkt_service import get_bkt_state as get_bkt_state_service, serialize_bkt_state

router = APIRouter()


@router.get("/bkt/{node_id}", response_model=BKTStateResponse)
async def get_bkt_state(
    node_id: str,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> BKTStateResponse:
    state = await get_bkt_state_service(str(current_user.id), node_id, db)
    if state is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="BKT state not found")
    return serialize_bkt_state(state)
