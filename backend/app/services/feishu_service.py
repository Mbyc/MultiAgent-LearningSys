"""飞书 Open API 服务

封装飞书 Open API 调用：
  - 获取 tenant_access_token
  - 发送消息卡片
  - 更新消息卡片
  - 构建卡片模板

实现阶段：Phase 2 (T2.3), Phase 6 (T6.2)
"""

# TODO: Phase 2 (T2.3) — 实现飞书 API 调用
# TODO: Phase 6 (T6.2) — 实现卡片模板
#
# import httpx
# from app.core.config import settings
#
# async def get_tenant_access_token() -> str:
#     """获取飞书 tenant_access_token（自动缓存 1 小时）"""
#     ...
#
# async def send_card(feishu_user_id: str, card_json: dict) -> str:
#     """向飞书用户发送卡片消息，返回 message_id"""
#     ...
#
# async def update_card(token: str, card_json: dict) -> bool:
#     """使用一次性 token 更新卡片内容"""
#     ...
#
# def build_review_reminder_card(node_title: str, p_lt: float) -> dict:
#     """构建复习提醒卡片模板"""
#     ...
#
# def build_research_complete_card(topic: str, summary: str) -> dict:
#     """构建研究完成通知卡片模板"""
#     ...
#
# def build_loading_card() -> dict:
#     """构建通用加载状态卡片"""
#     ...
