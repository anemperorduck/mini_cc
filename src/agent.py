"""Core agent loop: tool-calling with permission checks."""

import json

from src.api_client import DeepSeekClient
from src.context import ContextStore
from src.tools import TOOLS, execute_tool
from src.tools.permission import check as permission_check
from src.plan_mode import plan_state

MAX_TOOL_ROUNDS = 10


class Agent:
    def __init__(self):
        self.client = DeepSeekClient()
        self.context = ContextStore()

    def run(self, user_input: str) -> str:
        self.context.add("user", user_input)

        if self.context.is_near_limit():
            self.context.shrink()

        for _ in range(MAX_TOOL_ROUNDS):
            response = self.client.chat(self.context.get_messages(), TOOLS)

            if response.get("finish_reason") == "error":
                err = response.get("error", "Unknown API error")
                result = f"API Error: {err}"
                self.context.add("assistant", result)
                return result

            if response.get("type") == "text":
                text = response.get("content", "")
                self.context.add("assistant", text)
                return text

            if response.get("type") == "tool_calls":
                tool_calls = response["tool_calls"]

                self.context.add("assistant", tool_calls=tool_calls)

                for tc in tool_calls:
                    name = tc["name"]
                    try:
                        args = json.loads(tc["arguments"])
                    except json.JSONDecodeError:
                        err = f"Error: invalid JSON arguments: {tc['arguments']}"
                        self.context.add("tool", err, tool_call_id=tc["id"], name=name)
                        continue

                    if plan_state.is_planning and name not in {"read_file", "grep", "glob_tool"}:
                        denied = f"Blocked: '{name}' is a write tool. Plan mode is active — only read operations allowed. Type /execute to exit plan mode."
                        print(f"  🛑 {denied}")
                        self.context.add("tool", denied, tool_call_id=tc["id"], name=name)
                        continue

                    if not permission_check(name, args):
                        denied = f"User denied confirmation for {name}."
                        print(f"  ❌ {denied}")
                        self.context.add("tool", denied, tool_call_id=tc["id"], name=name)
                        continue

                    result = execute_tool(name, args)
                    self.context.add("tool", result, tool_call_id=tc["id"], name=name)

        return "Reached maximum tool rounds — stopping."
