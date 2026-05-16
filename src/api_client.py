"""DeepSeek API client via OpenAI-compatible interface."""

import os
from openai import OpenAI


class DeepSeekClient:
    def __init__(self):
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
        self.model = os.environ.get("DEEPSEEK_MODEL", "deepseek-chat")

    def chat(self, messages: list[dict], tools: list[dict] | None = None) -> dict:
        """Send a chat completion request. Returns the API response dict."""
        kwargs = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.7,
            "max_tokens": 4096,
        }
        if tools:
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

        if finish == "stop" or (finish != "tool_calls" and msg.content):
            result["content"] = msg.content or ""
            result["type"] = "text"
        elif finish == "tool_calls" and msg.tool_calls:
            result["type"] = "tool_calls"
            result["tool_calls"] = []
            for tc in msg.tool_calls:
                result["tool_calls"].append({
                    "id": tc.id,
                    "name": tc.function.name,
                    "arguments": tc.function.arguments,
                })
        else:
            result["content"] = msg.content or "(no response)"
            result["type"] = "text"

        return result
