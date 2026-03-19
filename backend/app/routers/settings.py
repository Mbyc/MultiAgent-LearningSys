"""Runtime settings routes."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.core.dependencies import CurrentUser, RequestLLMConfig
from app.core.llm import resolve_llm_config, validate_llm_connection
from app.models.schemas import TestLLMConnectionResponse

router = APIRouter()


@router.post("/test-llm", response_model=TestLLMConnectionResponse)
async def test_llm_connection(
    current_user: CurrentUser,
    llm_config: RequestLLMConfig,
) -> TestLLMConnectionResponse:
    del current_user
    try:
        result = await validate_llm_connection(resolve_llm_config(llm_config))
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"模型连接失败：{exc}") from exc

    return TestLLMConnectionResponse(
        success=True,
        model=result["model"],
        resolved_api_base=result["api_base"],
        message=result["message"],
    )
