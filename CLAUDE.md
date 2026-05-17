# CLAUDE.md — mini-cc Project Guide

## Overview

mini-cc is a minimal Claude Code-style CLI agent for learning Agent development. It uses DeepSeek (via OpenAI-compatible API) as the backing model.

## Architecture

```
main.py          → REPL loop + built-in commands (/plan, /execute, /exit, /help)
agent.py         → Tool-calling loop: send messages → receive response → execute tools → loop
api_client.py    → DeepSeek API wrapper (openai.OpenAI, base_url=https://api.deepseek.com/v1)
context.py       → ContextStore: message history, token estimation, budget management
plan_mode.py     → PlanState singleton: NORMAL / PLANNING state machine
tools/
  __init__.py    → Tool registry (6 tools in OpenAI function-calling JSON schema), dispatch
  files.py       → read_file, write_file, edit_file (exact string replace), grep, glob_tool
  bash.py        → Shell command execution via subprocess, dangerous pattern filter
  permission.py  → Read-only tools auto-allow; write tools prompt [Y/n]
```

## Data Flow

1. main.py reads user input in a REPL loop
2. Built-in commands (/plan, /execute, /exit) handled in main, everything else → Agent.run()
3. Agent appends user message to ContextStore, calls DeepSeek API with tool definitions
4. If model returns text → print + store, done
5. If model returns tool_calls → permission check → execute → store result → loop (max 10 rounds)
6. Plan mode: PLANNING state blocks write_file/edit_file/bash, only allows read_file/grep/glob_tool

## Key Design Decisions

- **No streaming**: full response per turn for simpler REPL rendering
- **No parallel tool calls**: one tool per turn simplifies the loop
- **Token estimation**: `len(json(messages)) * 0.5` — crude but zero-dependency
- **Context shrinking**: keep system + first 2 rounds + last 6 rounds when over budget
- **Edit tool**: exact string match replace (not line-based), errors on non-unique match
- **Bash safety**: string-match blocklist for `rm -rf /`, `sudo`, `mkfs`, fork bombs

## Environment

- Python >= 3.10, managed with `uv`
- Single dependency: `openai` (for API client)
- API key: `DEEPSEEK_API_KEY` env var (set in `.env`)
- Model: `DEEPSEEK_MODEL` env var (default: `deepseek-v4-flash`)

## Running

```bash
uv sync
uv run python src/main.py
```

## File Naming Convention

All internal code uses `src/` package prefix. Tool names in function-calling schema use snake_case to match Python functions.
