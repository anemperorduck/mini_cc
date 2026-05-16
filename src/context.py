"""Context store for message history and token management."""

import json

SYSTEM_PROMPT = """You are a mini Claude Code Agent — a CLI coding assistant.
You have tools to read, write, and edit files, search code, and run shell commands.

Rules:
- Read-only tools (read_file, grep, glob_tool) execute without asking
- Write tools (write_file, edit_file, bash) require user confirmation — you'll see "(awaiting confirmation)" if blocked
- When the user types /plan, you enter plan mode: research only, no modifications
- Be concise. Prefer editing existing files over creating new ones.
- Default to no comments in code unless the WHY is non-obvious.
- Always explain what you're about to do before calling a tool.
- If a tool result says the user denied confirmation, respect that and find another approach."""


class ContextStore:
    def __init__(self, token_budget: int = 8000):
        self.messages: list[dict] = [{"role": "system", "content": SYSTEM_PROMPT}]
        self.token_budget = token_budget
        self.round_count = 0

    def add(self, role: str, content: str | None = None,
            tool_calls: list[dict] | None = None,
            tool_call_id: str | None = None,
            name: str | None = None) -> None:
        msg = {"role": role}
        if content is not None:
            msg["content"] = content
        if tool_calls is not None:
            msg["tool_calls"] = tool_calls
        if tool_call_id is not None:
            msg["tool_call_id"] = tool_call_id
        if name is not None:
            msg["name"] = name
        self.messages.append(msg)
        if role == "user":
            self.round_count += 1

    def estimate_tokens(self) -> int:
        raw = json.dumps(self.messages, ensure_ascii=False)
        return int(len(raw) * 0.5)

    def is_near_limit(self, threshold: float = 0.8) -> bool:
        return self.estimate_tokens() > int(self.token_budget * threshold)

    def shrink(self) -> bool:
        """Trim middle rounds. Returns True if anything was trimmed."""
        if len(self.messages) <= 15:
            return False
        # keep system + first 2 rounds + last 6 rounds
        keep_first = 1 + 2 * 3  # system + 2 rounds (user + assistant + optional tool msgs)
        keep_last = 6 * 3       # last 6 rounds
        if len(self.messages) <= keep_first + keep_last:
            return False
        trimmed = self.messages[:keep_first] + self.messages[-keep_last:]
        if len(trimmed) < len(self.messages):
            self.messages = trimmed
            print("  [Context trimmed to stay within token budget]")
            return True
        return False

    def get_messages(self) -> list[dict]:
        return self.messages
