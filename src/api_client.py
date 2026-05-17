"""DeepSeek API client via OpenAI-compatible interface."""

import os
from pathlib import Path

from openai import OpenAI
from dotenv import load_dotenv


class DeepSeekClient:
    def __init__(self):
        # Python 不会自动读取 .env；先用 python-dotenv 加载项目根目录的配置。
        env_path = Path(__file__).resolve().parents[1] / ".env"
        load_dotenv(env_path)

        # DeepSeek 提供 OpenAI 兼容接口，所以这里直接复用 openai.OpenAI 客户端。
        api_key = os.environ.get("DEEPSEEK_API_KEY", "")
        if not api_key:
            raise RuntimeError(
                "DEEPSEEK_API_KEY environment variable not set.\n"
                "Get one at https://platform.deepseek.com/api_keys"
            )
        self.client = OpenAI(
            api_key=api_key,
            base_url="https://api.deepseek.com/v1",
        )
        # 模型名允许通过环境变量覆盖，方便在 deepseek-chat / deepseek-reasoner 间切换。
        self.model = os.environ.get("DEEPSEEK_MODEL", "deepseek-chat")

    def chat(self, messages: list[dict], tools: list[dict] | None = None) -> dict:
        """Send a chat completion request. Returns the API response dict."""
        # 这里组织的是 Chat Completions API 的请求参数。
        kwargs = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.7,
            "max_tokens": 4096,
        }
        if tools:
            # tool_choice=auto 表示让模型自己决定是否调用工具、调用哪个工具。
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "auto"

        try:
            response = self.client.chat.completions.create(**kwargs)
        except Exception as e:
            return {"error": str(e), "finish_reason": "error"}

        choice = response.choices[0]
        msg = choice.message
        finish = choice.finish_reason

        result = {"finish_reason": finish}

        # 对外统一成项目内部更简单的 dict 格式，Agent 不需要关心 SDK 对象结构。
        if finish == "stop" or (finish != "tool_calls" and msg.content):
            result["content"] = msg.content or ""
            result["type"] = "text"
        elif finish == "tool_calls" and msg.tool_calls:
            result["type"] = "tool_calls"
            result["tool_calls"] = []
            for tc in msg.tool_calls:
                # 只保留执行工具需要的字段：调用 id、函数名、参数 JSON。
                result["tool_calls"].append({
                    "id": tc.id,
                    "name": tc.function.name,
                    "arguments": tc.function.arguments,
                })
        else:
            result["content"] = msg.content or "(no response)"
            result["type"] = "text"

        return result
