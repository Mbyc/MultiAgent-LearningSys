"""Authentication service layer."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

import bcrypt
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.runtime_state import load_json, store_json
from app.core.security import create_access_token, create_refresh_token, verify_token
from app.models.orm import User
from app.models.schemas import UserResponse

BLACKLIST_PREFIX = "auth:blacklist:"


def _hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def _verify_password(password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), hashed_password.encode("utf-8"))


def _to_user_response(user: User) -> UserResponse:
    return UserResponse(id=str(user.id), email=user.email)


def _build_token_bundle(user: User) -> dict[str, object]:
    payload = {"sub": str(user.id), "email": user.email}
    return {
        "access_token": create_access_token(payload),
        "refresh_token": create_refresh_token(payload),
        "token_type": "bearer",
        "user": _to_user_response(user),
    }


def _blacklist_key(refresh_token: str) -> str:
    return f"{BLACKLIST_PREFIX}{refresh_token}"


async def is_token_revoked(refresh_token: str) -> bool:
    return bool(await load_json(_blacklist_key(refresh_token)))


async def register_user(email: str, password: str, db: AsyncSession) -> dict[str, object]:
    """Create a user and return the initial access/refresh tokens."""
    existing = await db.execute(select(User).where(User.email == email))
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")

    user = User(email=email, hashed_password=_hash_password(password))
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return _build_token_bundle(user)


async def login_user(email: str, password: str, db: AsyncSession) -> dict[str, object]:
    """Validate credentials and issue fresh tokens."""
    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    if user is None or not _verify_password(password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    return _build_token_bundle(user)


async def refresh_tokens(refresh_token: str, db: AsyncSession) -> dict[str, object]:
    """Validate a refresh token and issue a new access token."""
    if await is_token_revoked(refresh_token):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token revoked")

    try:
        payload = verify_token(refresh_token, token_type="refresh")
        user_uuid = UUID(str(payload["sub"]))
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token") from exc

    result = await db.execute(select(User).where(User.id == user_uuid))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")

    return {
        "access_token": create_access_token({"sub": str(user.id), "email": user.email}),
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "user": _to_user_response(user),
    }


async def logout_user(refresh_token: str) -> None:
    """Blacklist a refresh token until it expires."""
    try:
        payload = verify_token(refresh_token, token_type="refresh")
        exp = datetime.fromtimestamp(int(payload["exp"]), tz=UTC)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token") from exc

    ttl_seconds = max(int((exp - datetime.now(UTC)).total_seconds()), 1)
    await store_json(_blacklist_key(refresh_token), {"revoked": True}, ttl_seconds=ttl_seconds)
