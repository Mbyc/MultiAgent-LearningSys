"""认证服务

register_user()   — 注册新用户（bcrypt 密码哈希）
login_user()      — 登录验证
logout_user()     — 登出（Redis 黑名单）

实现阶段：Phase 1 (T1.1)
"""

# TODO: Phase 1 (T1.1) — 实现认证服务
#
# import bcrypt
# from sqlalchemy.ext.asyncio import AsyncSession
# from app.models.orm import User
# from app.core.security import create_access_token, create_refresh_token
#
# async def register_user(email: str, password: str, db: AsyncSession) -> User: ...
# async def login_user(email: str, password: str, db: AsyncSession) -> dict: ...
# async def logout_user(refresh_token: str) -> None: ...
