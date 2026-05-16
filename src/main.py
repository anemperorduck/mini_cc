"""REPL entry point for mini-cc agent."""

import sys

from src.agent import Agent
from src.plan_mode import plan_state

BANNER = r"""
  ╔══════════════════════════════════════╗
  ║        mini-cc  │  Claude Code Demo  ║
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

        # Built-in commands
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

        # Agent handles the rest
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
