"""Claude API客户端封装 - 支持Anthropic兼容端点"""

from dataclasses import dataclass, field
from typing import Any
import anthropic


@dataclass
class ClaudeClient:
    """Claude API客户端"""

    api_key: str
    model: str = "deepseek-v4-flash[1m]"
    base_url: str = "https://api.deepseek.com/anthropic"
    _client: anthropic.Anthropic = None

    def __post_init__(self):
        if self._client is None:
            self._client = anthropic.Anthropic(
                api_key=self.api_key,
                base_url=self.base_url
            )

    def chat(
        self,
        system_prompt: str,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
        max_tokens: int = 1024
    ) -> dict[str, Any]:
        """发送消息并获取响应"""
        kwargs = {
            "model": self.model,
            "max_tokens": max_tokens,
            "system": system_prompt,
            "messages": messages,
        }
        if tools:
            kwargs["tools"] = tools

        response = self._client.messages.create(**kwargs)

        content_parts = []
        tool_calls = []

        for block in response.content:
            if block.type == "text":
                content_parts.append(block.text)
            elif block.type == "tool_use":
                tool_calls.append({
                    "id": block.id,
                    "name": block.name,
                    "input": block.input
                })

        return {
            "content": "\n".join(content_parts),
            "tool_calls": tool_calls,
            "stop_reason": response.stop_reason
        }

    def chat_with_tool_loop(
        self,
        system_prompt: str,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        tool_handler: callable,
        max_iterations: int = 5
    ) -> dict[str, Any]:
        """发送消息并自动处理tool调用循环"""
        current_messages = messages.copy()
        all_tool_results = []

        for _ in range(max_iterations):
            response = self.chat(system_prompt, current_messages, tools)

            if not response["tool_calls"]:
                return {
                    "content": response["content"],
                    "tool_results": all_tool_results
                }

            # 添加assistant消息
            content_blocks = []
            if response["content"]:
                content_blocks.append({"type": "text", "text": response["content"]})
            for tc in response["tool_calls"]:
                content_blocks.append({
                    "type": "tool_use",
                    "id": tc["id"],
                    "name": tc["name"],
                    "input": tc["input"]
                })

            current_messages.append({
                "role": "assistant",
                "content": content_blocks
            })

            # 处理每个tool调用
            tool_results = []
            for tc in response["tool_calls"]:
                result = tool_handler(tc["name"], tc["input"])
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": tc["id"],
                    "content": str(result)
                })
                all_tool_results.append({"name": tc["name"], "input": tc["input"], "result": result})

            current_messages.append({
                "role": "user",
                "content": tool_results
            })

        return {
            "content": "达到最大迭代次数",
            "tool_results": all_tool_results
        }
