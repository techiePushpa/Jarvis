import os
import shutil
from pathlib import Path

from app.tools.registry import registry
from app.config import settings

SECRET_MARKERS = ("api_key", "apikey", "secret", "password", "token")


def _redact(text: str) -> str:
    """Very simple redaction of lines that look like they contain secrets."""
    out_lines = []
    for line in text.splitlines():
        low = line.lower()
        if any(m in low for m in SECRET_MARKERS) and ("=" in line or ":" in line):
            out_lines.append("[REDACTED LINE - looked like a secret]")
        else:
            out_lines.append(line)
    return "\n".join(out_lines)


@registry.register(
    "search_files",
    "Search for files by name (substring match) under a root directory.",
    {
        "type": "object",
        "properties": {
            "root": {"type": "string", "description": "Directory to search under"},
            "query": {"type": "string", "description": "Substring to match in file names"},
            "max_results": {"type": "integer", "default": 20},
        },
        "required": ["root", "query"],
        "additionalProperties": False,
    },
)
async def search_files(root: str, query: str, max_results: int = 20):
    root_path = Path(root).expanduser()
    if not root_path.exists():
        raise FileNotFoundError(f"Directory does not exist: {root}")
    matches = []
    for dirpath, _, filenames in os.walk(root_path):
        for fname in filenames:
            if query.lower() in fname.lower():
                matches.append(str(Path(dirpath) / fname))
                if len(matches) >= max_results:
                    return {"matches": matches}
    return {"matches": matches}


@registry.register(
    "read_text_file",
    "Read the contents of a plain text file (secrets are auto-redacted).",
    {
        "type": "object",
        "properties": {
            "path": {"type": "string"},
            "max_chars": {"type": "integer", "default": 5000},
        },
        "required": ["path"],
        "additionalProperties": False,
    },
)
async def read_text_file(path: str, max_chars: int = 5000):
    p = Path(path).expanduser()
    if not p.exists() or not p.is_file():
        raise FileNotFoundError(f"File not found: {path}")
    text = p.read_text(errors="ignore")[:max_chars]
    return {"content": _redact(text), "truncated": len(text) >= max_chars}


@registry.register(
    "rename_file",
    "Rename a file.",
    {
        "type": "object",
        "properties": {"path": {"type": "string"}, "new_name": {"type": "string"}},
        "required": ["path", "new_name"],
        "additionalProperties": False,
    },
)
async def rename_file(path: str, new_name: str):
    p = Path(path).expanduser()
    if not p.exists():
        raise FileNotFoundError(f"File not found: {path}")
    new_path = p.parent / new_name
    p.rename(new_path)
    return {"old_path": str(p), "new_path": str(new_path)}


@registry.register(
    "move_file",
    "Move a file to a new directory.",
    {
        "type": "object",
        "properties": {"path": {"type": "string"}, "destination_dir": {"type": "string"}},
        "required": ["path", "destination_dir"],
        "additionalProperties": False,
    },
)
async def move_file(path: str, destination_dir: str):
    p = Path(path).expanduser()
    dest_dir = Path(destination_dir).expanduser()
    if not p.exists():
        raise FileNotFoundError(f"File not found: {path}")
    dest_dir.mkdir(parents=True, exist_ok=True)
    new_path = dest_dir / p.name
    shutil.move(str(p), str(new_path))
    return {"old_path": str(p), "new_path": str(new_path)}


@registry.register(
    "delete_file",
    "Delete a file. DANGEROUS: requires user confirmation.",
    {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"], "additionalProperties": False},
    dangerous=True,
)
async def delete_file(path: str):
    p = Path(path).expanduser()
    if not p.exists():
        raise FileNotFoundError(f"File not found: {path}")
    p.unlink()
    return {"deleted": str(p)}
