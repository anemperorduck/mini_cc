"""Permission gate for tool execution."""

from src.tools import READ_ONLY_TOOLS, WRITE_TOOLS


def summarize_params(params: dict) -> str:
    """Truncate long param values for display."""
    parts = []
    for k, v in params.items():
        s = str(v)
        if len(s) > 80:
            s = s[:77] + "..."
        parts.append(f"{k}={s!r}")
    return ", ".join(parts)


def check(tool_name: str, params: dict) -> bool:
    """Return True if tool is allowed to execute without confirmation.
    Read-only tools auto-allow; write tools prompt the user."""
    if tool_name in READ_ONLY_TOOLS:
        return True
    if tool_name in WRITE_TOOLS:
        summary = summarize_params(params)
        print(f"  ⚠  About to run: {tool_name}({summary})")
        try:
            answer = input("  Allow? [Y/n] ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print()
            return False
        return answer in ("", "y", "yes")
    return False
