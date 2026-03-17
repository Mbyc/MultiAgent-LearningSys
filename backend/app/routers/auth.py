"""认证路由

POST /auth/register  — 用户注册
POST /auth/login     — 用户登录，返回 Access + Refresh Token
POST /auth/refresh   — 刷新 Access Token
POST /auth/logout    — 登出（将 Refresh Token 加入黑名单）

实现细节：Phase 1 (T1.1)
"""

from fastapi import APIRouter

router = APIRouter()


@router.post("/register")
async def register():
    """用户注册 — Phase 1 (T1.1) 实现"""
    # TODO: Phase 1 (T1.1)
    raise NotImplementedError


@router.post("/login")
async def login():
    """用户登录 — Phase 1 (T1.1) 实现"""
    # TODO: Phase 1 (T1.1)
    raise NotImplementedError


@router.post("/refresh")
async def refresh_token():
    """刷新 Access Token — Phase 1 (T1.1) 实现"""
    # TODO: Phase 1 (T1.1)
    raise NotImplementedError


@router.post("/logout")
async def logout():
    """登出 — Phase 1 (T1.1) 实现"""
    # TODO: Phase 1 (T1.1)
    raise NotImplementedError
