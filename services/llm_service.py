"""
大模型服务 - 支持多服务商配置
"""

import httpx
from typing import Optional, AsyncGenerator
import json


class LLMService:
    """大模型调用服务"""

    def __init__(
        self, base_url: str, api_key: str, model: str, options: Optional[dict] = None
    ):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.options = options or {}
        self.client = httpx.Client(
            base_url=self.base_url,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            timeout=120.0,
        )

    def chat(self, messages: list[dict], **kwargs) -> str:
        """
        发送聊天请求

        Args:
            messages: 消息列表 [{"role": "user|assistant|system", "content": "..."}]
            **kwargs: 额外参数如 temperature, max_tokens 等

        Returns:
            模型回复内容
        """
        payload = {"model": self.model, "messages": messages, **self.options, **kwargs}

        response = self.client.post("/chat/completions", json=payload)
        response.raise_for_status()
        data = response.json()

        return data["choices"][0]["message"]["content"]

    async def chat_stream(
        self, messages: list[dict], **kwargs
    ) -> AsyncGenerator[str, None]:
        """流式对话"""
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": True,
            **self.options,
            **kwargs,
        }

        async with httpx.AsyncClient(
            base_url=self.base_url,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            timeout=120.0,
        ) as client:
            async with client.stream(
                "POST", "/chat/completions", json=payload
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        data = line[6:]
                        if data == "[DONE]":
                            break
                        try:
                            chunk = json.loads(data)
                            content = (
                                chunk["choices"][0].get("delta", {}).get("content", "")
                            )
                            if content:
                                yield content
                        except json.JSONDecodeError:
                            continue

    def extract_json(self, messages: list[dict], schema: Optional[dict] = None) -> dict:
        """提取 JSON 格式响应"""
        system_prompt = (
            "你是一个数据提取助手。请始终以 JSON 格式回复，不要包含任何 Markdown 格式。"
        )
        if schema:
            system_prompt += f"\nJSON Schema:\n{json.dumps(schema, ensure_ascii=False)}"

        messages_with_system = [{"role": "system", "content": system_prompt}, *messages]

        response = self.chat(messages_with_system, temperature=0.1)

        # 清理可能的 Markdown 标记
        response = response.strip()
        if response.startswith("```json"):
            response = response[7:]
        if response.startswith("```"):
            response = response[3:]
        if response.endswith("```"):
            response = response[:-3]

        return json.loads(response.strip())
