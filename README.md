# mini-cc

A minimal Claude Code-style CLI agent for learning Agent development. Powered by DeepSeek.

## Setup

```bash
# 1. Set your API key
export DEEPSEEK_API_KEY="sk-your-key-here"

# 2. Install dependencies (requires uv)
uv sync

# 3. Run
uv run python -m src.main
```

## Usage

```
> Read the file pyproject.toml
> Create a new file hello.py that prints "hello world"
> Search for all Python files containing "import"
> /plan Add type hints to all functions
> /execute
> /exit
```

## Commands

| Command        | Description                             |
| -------------- | --------------------------------------- |
| `/plan <desc>` | Enter plan mode (read-only research)    |
| `/execute`     | Exit plan mode, resume normal operation |
| `/exit`        | Quit                                    |
| `/help`        | Show help                               |
| Ctrl+C         | Interrupt current action                |

## Architecture

```
main.py          REPL loop + built-in commands
agent.py         Tool-calling loop, permission dispatch
api_client.py    DeepSeek API (OpenAI-compatible)
context.py       Message history, token budget
plan_mode.py     NORMAL/PLANNING state machine
tools/
  __init__.py    Tool registry (OpenAI function-calling schemas)
  files.py       read_file, write_file, edit_file, grep, glob_tool
  bash.py        Shell command execution
  permission.py  Read-only auto-allow, write tools confirm
```
