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
        # client 负责和 DeepSeek/OpenAI-compatible API 通信。
        self.client = DeepSeekClient()
        # context 保存系统提示、用户消息、助手回复和工具结果，下一轮会一起发给模型。
        self.context = ContextStore()

    def run(self, user_input: str) -> str:
        # 每次用户输入都先写入上下文，让模型能看到完整对话历史。
        self.context.add("user", user_input)

        if self.context.is_near_limit():
            # 上下文太长时裁掉中间部分，保留开头规则和最近几轮对话。
            self.context.shrink()

        # 模型可能连续多次要求调用工具：调用工具 -> 把结果发回模型 -> 模型继续决定。
        for _ in range(MAX_TOOL_ROUNDS):
            response = self.client.chat(self.context.get_messages(), TOOLS)

            if response.get("finish_reason") == "error":
                err = response.get("error", "Unknown API error")
                result = f"API Error: {err}"
                self.context.add("assistant", result)
                return result

            if response.get("type") == "text":
                # 如果模型直接返回文本，本轮就结束。
                text = response.get("content", "")
                self.context.add("assistant", text)
                return text

            if response.get("type") == "tool_calls":
                tool_calls = response["tool_calls"]

                # OpenAI/DeepSeek 协议要求：工具调用本身也要作为 assistant 消息保存。
                self.context.add("assistant", tool_calls=tool_calls)

                for tc in tool_calls:
                    name = tc["name"]
                    try:
                        # 模型给的工具参数是 JSON 字符串，这里转成 Python dict。
                        args = json.loads(tc["arguments"])
                    except json.JSONDecodeError:
                        err = f"Error: invalid JSON arguments: {tc['arguments']}"
                        self.context.add("tool", err, tool_call_id=tc["id"], name=name)
                        continue

                    if plan_state.is_planning and name not in {"read_file", "grep", "glob_tool"}:
                        # 计划模式只允许读操作，防止模型在“先讨论方案”时直接改文件或跑命令。
                        denied = f"Blocked: '{name}' is a write tool. Plan mode is active — only read operations allowed. Type /execute to exit plan mode."
                        print(f"  🛑 {denied}")
                        self.context.add("tool", denied, tool_call_id=tc["id"], name=name)
                        continue

                    if not permission_check(name, args):
                        # 写操作需要用户确认；拒绝结果也要反馈给模型，让它知道不能继续这条路。
                        denied = f"User denied confirmation for {name}."
                        print(f"  ❌ {denied}")
                        self.context.add("tool", denied, tool_call_id=tc["id"], name=name)
                        continue

                    # 真正执行工具，并把结果作为 tool 消息塞回上下文。
                    result = execute_tool(name, args)
                    self.context.add("tool", result, tool_call_id=tc["id"], name=name)

        return "Reached maximum tool rounds — stopping."
