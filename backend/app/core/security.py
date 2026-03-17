"""JWT 安全工具函数

Access Token（15分钟）与 Refresh Token（7天）的创建与校验。
实现细节见 specs/0002-design.md §10.1
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import jwt

from app.core.config import settings


def create_access_token(data: dict[str, Any]) -> str:
    """创建 Access Token（有效期 ACCESS_TOKEN_EXPIRE_MINUTES）"""
    payload = data.copy()
    expire = datetime.now(UTC) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload.update({"exp": expire, "type": "access"})
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def create_refresh_token(data: dict[str, Any]) -> str:
    """创建 Refresh Token（有效期 REFRESH_TOKEN_EXPIRE_DAYS）"""
    payload = data.copy()
    expire = datetime.now(UTC) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    payload.update({"exp": expire, "type": "refresh"})
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def verify_token(token: str, token_type: str = "access") -> dict[str, Any]:
    """校验 JWT Token，返回 payload 或抛出异常

    Raises:
        jwt.ExpiredSignatureError: Token 已过期
        jwt.InvalidTokenError: Token 无效
        ValueError: Token 类型不匹配
    """
    payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
    if payload.get("type") != token_type:
        raise ValueError(f"Token type mismatch: expected {token_type}")
    return payload
