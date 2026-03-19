"""Shared FastAPI dependency helpers."""

from __future__ import annotations

from typing import Annotated
from uuid import UUID

import jwt
from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.llm import LLMRuntimeConfig
from app.core.security import verify_token
from app.models.orm import User

bearer_scheme = HTTPBearer(auto_error=True)


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer_scheme)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    """Resolve the current user from the access token."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="无效的认证凭据。",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = verify_token(credentials.credentials, token_type="access")
        user_id = payload.get("sub")
        if not user_id:
            raise credentials_exception
        user_uuid = UUID(str(user_id))
    except (jwt.ExpiredSignatureError, jwt.InvalidTokenError, ValueError):
        raise credentials_exception

    result = await db.execute(select(User).where(User.id == user_uuid))
    user = result.scalar_one_or_none()
    if user is None:
        raise credentials_exception
    return user


def _normalize_optional_header(value: str | None) -> str:
    return str(value or "").strip()


async def get_request_llm_config(
    api_key: Annotated[str | None, Header(alias="X-LLM-Api-Key")] = None,
    api_base: Annotated[str | None, Header(alias="X-LLM-Base-Url")] = None,
    planner_model: Annotated[str | None, Header(alias="X-LLM-Planner-Model")] = None,
    searcher_model: Annotated[str | None, Header(alias="X-LLM-Searcher-Model")] = None,
    researcher_model: Annotated[str | None, Header(alias="X-LLM-Researcher-Model")] = None,
    teacher_model: Annotated[str | None, Header(alias="X-LLM-Teacher-Model")] = None,
    judge_model: Annotated[str | None, Header(alias="X-LLM-Judge-Model")] = None,
) -> LLMRuntimeConfig:
    return LLMRuntimeConfig(
        api_key=_normalize_optional_header(api_key),
        api_base=_normalize_optional_header(api_base),
        planner_model=_normalize_optional_header(planner_model),
        searcher_model=_normalize_optional_header(searcher_model),
        researcher_model=_normalize_optional_header(researcher_model),
        teacher_model=_normalize_optional_header(teacher_model),
        judge_model=_normalize_optional_header(judge_model),
    )


CurrentUser = Annotated[User, Depends(get_current_user)]
RequestLLMConfig = Annotated[LLMRuntimeConfig, Depends(get_request_llm_config)]
