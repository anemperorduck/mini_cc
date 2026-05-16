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

    cmd_lower = command.lower().replace(" ", "")
    for pattern in DANGEROUS_PATTERNS:
        if pattern.lower().replace(" ", "") in cmd_lower:
            return f"Error: command blocked (matches dangerous pattern: {pattern})"

    if "sudo" in command.split():
        return "Error: sudo commands are blocked."

    try:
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
            output += "\n[stderr]\n" + result.stderr
        if result.returncode != 0:
            output += f"\n[exit code: {result.returncode}]"
        return output.strip() or "(no output)"
    except subprocess.TimeoutExpired:
        return f"Error: command timed out after {timeout}s"
    except Exception as e:
        return f"Error executing command: {e}"
