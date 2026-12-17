import json
from typing import Any, Callable

import psutil

from app.db import (
    fetch_reminders,
    insert_reminder,
    insert_support_ticket,
    insert_task,
)


def get_system_stats() -> dict[str, Any]:
    """Return safe, read-only host CPU, memory, and disk usage stats."""
    cpu_percent = psutil.cpu_percent(interval=0.1)
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage("/")
    return {
        "cpu_percent": round(cpu_percent, 1),
        "memory_percent": round(mem.percent, 1),
        "memory_available_gb": round(mem.available / (1024**3), 2),
        "disk_percent": round(disk.percent, 1),
    }


def list_reminders() -> list[dict[str, Any]]:
    """Return recent reminders from SQLite."""
    return fetch_reminders()


def add_reminder(text: str) -> dict[str, Any]:
    """Add a reminder to SQLite."""
    cleaned = text.strip()
    if not cleaned:
        raise ValueError("Reminder text cannot be empty.")
    return insert_reminder(cleaned)


def log_task(text: str) -> dict[str, Any]:
    """Log a task to SQLite."""
    cleaned = text.strip()
    if not cleaned:
        raise ValueError("Task text cannot be empty.")
    return insert_task(cleaned)


def log_support_ticket(name: str, summary: str, language: str = "English") -> dict[str, Any]:
    """Log a structured public support ticket to SQLite."""
    clean_name = (name or "Caller").strip()
    clean_summary = summary.strip()
    clean_lang = (language or "English").strip()
    if not clean_summary:
        raise ValueError("Support ticket summary cannot be empty.")
    return insert_support_ticket(clean_name, clean_summary, clean_lang)


ADMIN_TOOL_ALLOWLIST: dict[str, Callable[..., Any]] = {
    "get_system_stats": get_system_stats,
    "list_reminders": list_reminders,
    "add_reminder": add_reminder,
    "log_task": log_task,
}

PUBLIC_TOOL_ALLOWLIST: dict[str, Callable[..., Any]] = {
    "log_support_ticket": log_support_ticket,
}


def get_tool_schemas(mode: str) -> list[dict[str, Any]]:
    """Return LiteLLM/OpenAI-compatible tool schemas for the given caller mode."""
    if mode == "admin":
        return [
            {
                "type": "function",
                "function": {
                    "name": "get_system_stats",
                    "description": "Get current CPU, memory, and disk usage of the host machine.",
                    "parameters": {"type": "object", "properties": {}, "required": []},
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "list_reminders",
                    "description": "List recent reminders.",
                    "parameters": {"type": "object", "properties": {}, "required": []},
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "add_reminder",
                    "description": "Save a new reminder.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "text": {"type": "string", "description": "The reminder text."}
                        },
                        "required": ["text"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "log_task",
                    "description": "Log a new task to the task list.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "text": {"type": "string", "description": "The task description."}
                        },
                        "required": ["text"],
                    },
                },
            },
        ]

    return [
        {
            "type": "function",
            "function": {
                "name": "log_support_ticket",
                "description": "Log a structured support ticket or message from the caller.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string", "description": "Caller's name."},
                        "summary": {"type": "string", "description": "Short summary of the request."},
                        "language": {
                            "type": "string",
                            "description": "Language of the caller (English, Hindi, or Telugu).",
                        },
                    },
                    "required": ["name", "summary", "language"],
                },
            },
        }
    ]


def execute_tool(mode: str, tool_name: str, arguments: dict[str, Any] | str | None = None) -> Any:
    """Execute an allow-listed tool for the given mode ('admin' or 'public')."""
    allowlist = ADMIN_TOOL_ALLOWLIST if mode == "admin" else PUBLIC_TOOL_ALLOWLIST
    if tool_name not in allowlist:
        raise PermissionError(f"Tool '{tool_name}' is not allowed in '{mode}' mode.")

    if isinstance(arguments, str):
        parsed_args = json.loads(arguments) if arguments.strip() else {}
    elif isinstance(arguments, dict):
        parsed_args = arguments
    else:
        parsed_args = {}

    return allowlist[tool_name](**parsed_args)
