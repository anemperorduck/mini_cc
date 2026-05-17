"""File operation tools: read, write, edit, grep, glob."""

import re
from pathlib import Path


def read_file(file_path: str, offset: int = 0, limit: int | None = None) -> str:
    """Read a file with optional offset and line limit."""
    p = Path(file_path)
    if not p.exists():
        return f"Error: file not found: {file_path}"
    if p.is_dir():
        return f"Error: path is a directory: {file_path}"
    try:
        lines = p.read_text(encoding="utf-8").splitlines()
    except Exception as e:
        return f"Error reading file: {e}"
    if offset:
        lines = lines[offset:]
    if limit is not None:
        lines = lines[:limit]
    result = []
    # 给每一行加行号，方便模型之后用 edit_file 精确定位要改的文本。
    for i, line in enumerate(lines):
        result.append(f"{offset + i + 1:>6}\t{line}")
    return "\n".join(result)


def write_file(file_path: str, content: str) -> str:
    """Write (overwrite) a file with the given content."""
    p = Path(file_path)
    try:
        # 允许写入新文件：父目录不存在时先创建。
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return f"File written: {file_path} ({len(content)} chars)"
    except Exception as e:
        return f"Error writing file: {e}"


def edit_file(file_path: str, old_string: str, new_string: str) -> str:
    """Replace old_string with new_string in file. Error if old_string is not unique."""
    p = Path(file_path)
    if not p.exists():
        return f"Error: file not found: {file_path}"
    try:
        text = p.read_text(encoding="utf-8")
    except Exception as e:
        return f"Error reading file: {e}"
    count = text.count(old_string)
    if count == 0:
        return "Error: old_string not found in file"
    if count > 1:
        # 要求 old_string 唯一，避免模型一次替换到多个意外位置。
        return f"Error: old_string appears {count} times in file — must be unique"
    text = text.replace(old_string, new_string, 1)
    try:
        p.write_text(text, encoding="utf-8")
        return f"Edit applied to {file_path}"
    except Exception as e:
        return f"Error writing file: {e}"


def grep(pattern: str, path: str = ".", glob: str | None = None) -> str:
    """Search files for lines matching a regex pattern."""
    root = Path(path)
    if not root.exists():
        return f"Error: path not found: {path}"
    results = []
    try:
        pat = re.compile(pattern)
    except re.error as e:
        return f"Error: invalid regex: {e}"
    files_iter = root.rglob(glob or "*")
    for fp in files_iter:
        if not fp.is_file():
            continue
        # 跳过 .git、.venv 这类隐藏目录，减少噪音和误读。
        if any(part.startswith(".") for part in fp.parts):
            continue
        if fp.suffix in (".pyc", ".pyo", ".egg-info"):
            continue
        try:
            for lineno, line in enumerate(fp.read_text(encoding="utf-8").splitlines(), 1):
                if pat.search(line):
                    results.append(f"{fp}:{lineno}: {line.strip()}")
        except Exception:
            continue
    if not results:
        return "No matches found."
    return "\n".join(results[:50])


def glob_tool(pattern: str) -> str:
    """Match files by glob pattern."""
    # glob 只列文件路径，不读取内容，适合先让模型了解项目结构。
    matches = sorted(Path().glob(pattern))
    if not matches:
        return "No files matched."
    return "\n".join(str(m) for m in matches[:50])
