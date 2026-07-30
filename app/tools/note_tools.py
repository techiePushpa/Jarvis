from datetime import datetime

from app.tools.registry import registry
from app.memory.db import get_db


@registry.register(
    "create_note",
    "Save a short note for later.",
    {
        "type": "object",
        "properties": {"content": {"type": "string"}},
        "required": ["content"],
        "additionalProperties": False,
    },
)
async def create_note(content: str):
    db = get_db()
    cur = db.execute(
        "INSERT INTO notes (content, created_at) VALUES (?, ?)",
        (content, datetime.utcnow().isoformat()),
    )
    db.commit()
    return {"id": cur.lastrowid, "content": content}


@registry.register(
    "list_notes",
    "List saved notes, most recent first.",
    {"type": "object", "properties": {"limit": {"type": "integer", "default": 20}}, "additionalProperties": False},
)
async def list_notes(limit: int = 20):
    db = get_db()
    rows = db.execute(
        "SELECT id, content, created_at FROM notes ORDER BY id DESC LIMIT ?", (limit,)
    ).fetchall()
    return [dict(r) for r in rows]


@registry.register(
    "create_todo",
    "Create a TODO item.",
    {
        "type": "object",
        "properties": {"task": {"type": "string"}, "due": {"type": "string", "description": "ISO date, optional"}},
        "required": ["task"],
        "additionalProperties": False,
    },
)
async def create_todo(task: str, due: str = ""):
    db = get_db()
    cur = db.execute(
        "INSERT INTO todos (task, due, done, created_at) VALUES (?, ?, 0, ?)",
        (task, due, datetime.utcnow().isoformat()),
    )
    db.commit()
    return {"id": cur.lastrowid, "task": task, "due": due}


@registry.register(
    "list_todos",
    "List TODO items.",
    {
        "type": "object",
        "properties": {"include_done": {"type": "boolean", "default": False}},
        "additionalProperties": False,
    },
)
async def list_todos(include_done: bool = False):
    db = get_db()
    query = "SELECT * FROM todos" if include_done else "SELECT * FROM todos WHERE done = 0"
    rows = db.execute(query).fetchall()
    return [dict(r) for r in rows]


@registry.register(
    "complete_todo",
    "Mark a TODO item as done by its id.",
    {"type": "object", "properties": {"todo_id": {"type": "integer"}}, "required": ["todo_id"], "additionalProperties": False},
)
async def complete_todo(todo_id: int):
    db = get_db()
    db.execute("UPDATE todos SET done = 1 WHERE id = ?", (todo_id,))
    db.commit()
    return {"completed_id": todo_id}


@registry.register(
    "create_reminder",
    "Create a reminder for a specific date/time.",
    {
        "type": "object",
        "properties": {
            "text": {"type": "string"},
            "remind_at": {"type": "string", "description": "ISO 8601 datetime"},
        },
        "required": ["text", "remind_at"],
        "additionalProperties": False,
    },
)
async def create_reminder(text: str, remind_at: str):
    db = get_db()
    cur = db.execute(
        "INSERT INTO reminders (text, remind_at, created_at) VALUES (?, ?, ?)",
        (text, remind_at, datetime.utcnow().isoformat()),
    )
    db.commit()
    return {"id": cur.lastrowid, "text": text, "remind_at": remind_at}


@registry.register(
    "list_reminders",
    "List upcoming reminders.",
    {"type": "object", "properties": {}, "additionalProperties": False},
)
async def list_reminders():
    db = get_db()
    rows = db.execute("SELECT * FROM reminders ORDER BY remind_at ASC").fetchall()
    return [dict(r) for r in rows]
