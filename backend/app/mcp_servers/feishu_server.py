"""飞书 MCP Server

使用 FastMCP 框架，transport 为 stdio。

工具列表（见 specs/0002-design.md §6.4）：
  - send_feishu_card    向指定用户发送交互卡片
  - update_feishu_card  使用一次性 token 更新已发送的卡片

实现阶段：Phase 2 (T2.3)
"""

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("feishu")


@mcp.tool()
async def send_feishu_card(
    feishu_user_id: str,
    card_json: dict,
) -> str:
    """向指定飞书用户发送交互卡片，返回 message_id

    Args:
        feishu_user_id: 飞书用户 open_id
        card_json: 卡片 JSON 2.0 结构体
    """
    # TODO: Phase 2 (T2.3) — 调用 feishu_service.send_card()
    return ""


@mcp.tool()
async def update_feishu_card(token: str, card_json: dict) -> bool:
    """使用一次性 token 更新已发送的飞书卡片

    Args:
        token: 飞书卡片 update token（一次性，有效期 30 分钟）
        card_json: 新的卡片 JSON 结构体
    """
    # TODO: Phase 2 (T2.3) — 调用 feishu_service.update_card()
    return False


if __name__ == "__main__":
    mcp.run()
