"""Tool registry and dispatch."""

from src.tools import files
from src.tools import bash

# 这里声明“模型能看到哪些工具、每个工具需要哪些参数”。
# 这些 schema 会原样传给 Chat Completions API 的 tools 参数。
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read a file from the local filesystem. Returns content with line numbers.",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string", "description": "Absolute path to the file"},
                    "offset": {"type": "integer", "description": "Start reading from this line number"},
                    "limit": {"type": "integer", "description": "Maximum number of lines to read"},
                },
                "required": ["file_path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Write (overwrite) a file with the given content. Creates parent directories if needed.",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string", "description": "Absolute path to the file"},
                    "content": {"type": "string", "description": "Content to write"},
                },
                "required": ["file_path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "edit_file",
            "description": "Replace an exact string in a file. Error if old_string is not unique in the file.",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string", "description": "Absolute path to the file"},
                    "old_string": {"type": "string", "description": "Exact text to replace (must be unique in file)"},
                    "new_string": {"type": "string", "description": "Text to replace it with"},
                },
                "required": ["file_path", "old_string", "new_string"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "grep",
            "description": "Search files for lines matching a regex pattern.",
            "parameters": {
                "type": "object",
                "properties": {
                    "pattern": {"type": "string", "description": "Regex pattern to search for"},
                    "path": {"type": "string", "description": "Directory to search in (default: current)"},
                    "glob": {"type": "string", "description": "Optional glob to filter files"},
                },
                "required": ["pattern"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "glob_tool",
            "description": "Match files by glob pattern.",
            "parameters": {
                "type": "object",
                "properties": {
                    "pattern": {"type": "string", "description": "Glob pattern, e.g. 'src/**/*.py'"},
                },
                "required": ["pattern"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "bash",
            "description": "Execute a shell command. Returns stdout + stderr. Dangerous commands are blocked.",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {"type": "string", "description": "The shell command to execute"},
                    "timeout": {"type": "integer", "description": "Timeout in seconds (default: 120)"},
                },
                "required": ["command"],
            },
        },
    },
]

READ_ONLY_TOOLS = {"read_file", "grep", "glob_tool"}
WRITE_TOOLS = {"write_file", "edit_file", "bash"}

# 工具名到实际 Python 函数的映射；模型只会返回字符串 name，执行时靠它找到函数。
TOOL_FUNCTIONS = {
    "read_file": files.read_file,
    "write_file": files.write_file,
    "edit_file": files.edit_file,
    "grep": files.grep,
    "glob_tool": files.glob_tool,
    "bash": bash.execute,
}


def execute_tool(name: str, params: dict) -> str:
    """Dispatch a tool call by name. Returns the result string."""
    fn = TOOL_FUNCTIONS.get(name)
    if fn is None:
        return f"Error: unknown tool '{name}'"
    try:
        # **params 会把模型传来的 JSON 参数展开成函数关键字参数。
        return fn(**params)
    except TypeError as e:
        return f"Error: invalid parameters for {name}: {e}"
    except Exception as e:
        return f"Error executing {name}: {e}"
