"""Mock LLM 基础设施，供 Agent StateGraph 单元测试使用

见 specs/0003-implementation-plan.md §3.1
"""

from __future__ import annotations

from langchain_core.messages import AIMessage


class MockLLM:
    """可配置响应内容的 Mock LLM，用于 StateGraph 单元测试

    用法：
        mock = MockLLM({"generate_plan": '{"nodes": [...]}', "default": "mock response"})
    """

    def __init__(self, responses: dict[str, str] | None = None) -> None:
        self.responses = responses or {}
        self.call_log: list[dict] = []

    async def ainvoke(self, messages: list, **kwargs: object) -> AIMessage:
        node_name = str(kwargs.get("node_name", "default"))
        content = self.responses.get(node_name, self.responses.get("default", "mock response"))
        self.call_log.append({"node": node_name, "response": content})
        return AIMessage(content=content)

    def invoke(self, messages: list, **kwargs: object) -> AIMessage:
        node_name = str(kwargs.get("node_name", "default"))
        content = self.responses.get(node_name, self.responses.get("default", "mock response"))
        self.call_log.append({"node": node_name, "response": content})
        return AIMessage(content=content)


class MockMCPClient:
    """Mock MCP Client，用于 Agent 单元测试"""

    def __init__(self, tool_responses: dict[str, object] | None = None) -> None:
        self.tool_responses = tool_responses or {}
        self.call_log: list[dict] = []

    async def call_tool(self, server: str, tool_name: str, args: dict) -> object:
        key = f"{server}.{tool_name}"
        response = self.tool_responses.get(key, self.tool_responses.get(tool_name))
        self.call_log.append({"server": server, "tool": tool_name, "args": args})
        return response
