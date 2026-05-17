"""Bash command execution tool."""

import subprocess

DANGEROUS_PATTERNS = [
    "rm -rf /",
    "rm -rf --no-preserve-root",
    "mkfs.",
    "dd if=",
    ":(){ :|:& };:",
    "chmod 777 /",
    "> /dev/sda",
]


def execute(command: str, timeout: int = 120) -> str:
    """Execute a shell command and return stdout + stderr."""

    # 先做一层非常朴素的危险命令拦截；这不是沙盒，只是最低限度的防误操作。
    cmd_lower = command.lower().replace(" ", "")
    for pattern in DANGEROUS_PATTERNS:
        if pattern.lower().replace(" ", "") in cmd_lower:
            return f"Error: command blocked (matches dangerous pattern: {pattern})"

    # sudo 会提升系统权限，学习项目里直接禁止。
    if "sudo" in command.split():
        return "Error: sudo commands are blocked."

    try:
        # shell=True 让命令按用户当前 shell 语法执行，但也意味着更依赖前面的确认和拦截。
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=".",
        )
        output = result.stdout
        if result.stderr:
            # stderr 不一定代表失败，但要保留给模型/用户判断。
            output += "\n[stderr]\n" + result.stderr
        if result.returncode != 0:
            output += f"\n[exit code: {result.returncode}]"
        return output.strip() or "(no output)"
    except subprocess.TimeoutExpired:
        return f"Error: command timed out after {timeout}s"
    except Exception as e:
        return f"Error executing command: {e}"
