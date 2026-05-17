"""REPL entry point for mini-cc agent."""

import sys
from pathlib import Path

# 兼容两种启动方式：
# 1. 推荐：uv run python -m src.main
# 2. 直接：uv run python .\src\main.py
# 第二种方式会把 src/ 当成 sys.path 起点，导致 import src.agent 失败；
# 所以这里手动把项目根目录加入导入路径。
if __package__ is None or __package__ == "":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.agent import Agent
from src.plan_mode import plan_state

BANNER = r"""
  ╔══════════════════════════════════════╗
  ║     mini-cc     │  Claude Code Demo  ║
  ║  DeepSeek-powered CLI coding agent   ║
  ╠══════════════════════════════════════╣
  ║  /plan <desc>  Enter plan mode       ║
  ║  /execute      Exit plan mode        ║
  ║  /exit         Quit                  ║
  ║  Ctrl+C        Interrupt             ║
  ╚══════════════════════════════════════╝
"""


def main():
    print(BANNER)
    try:
        # Agent 会初始化 API 客户端和上下文存储；如果环境变量缺失，会在这里启动失败。
        agent = Agent()
    except RuntimeError as e:
        print(f"Startup error: {e}")
        sys.exit(1)

    print("Ready. Type a request or /help.\n")

    while True:
        try:
            user_input = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye.")
            break

        if not user_input:
            continue

        # 这些斜杠命令由 REPL 自己处理，不会发送给模型。
        if user_input == "/exit":
            print("Goodbye.")
            break

        if user_input.startswith("/plan"):
            desc = user_input[len("/plan"):].strip()
            msg = plan_state.enter_planning(desc)
            print(f"  {msg}")
            continue

        if user_input == "/execute":
            msg = plan_state.enter_normal()
            print(f"  {msg}")
            continue

        if user_input == "/help":
            print("  /plan <desc>  — Enter plan mode (read-only)")
            print("  /execute      — Exit plan mode")
            print("  /exit         — Quit")
            print("  Type anything else to chat with the agent.")
            continue

        # 普通自然语言请求交给 Agent；Agent 内部可能会调用工具、改文件或跑命令。
        try:
            response = agent.run(user_input)
        except KeyboardInterrupt:
            print("\n  Interrupted.")
            continue
        except Exception as e:
            print(f"\n  Agent error: {e}")
            continue

        print(f"\n{response}\n")


if __name__ == "__main__":
    main()
