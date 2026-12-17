import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.tools import execute_tool, get_tool_schemas
from app.voice_utils import is_admin_caller, sanitize_for_voice


def test_twiml_returns_conversation_relay(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("PUBLIC_HOST", raising=False)
    client = TestClient(app)
    resp = client.post("/twiml", headers={"host": "demo.ngrok-free.app"})
    assert resp.status_code == 200
    assert "application/xml" in resp.headers["content-type"]
    assert "<ConversationRelay" in resp.text
    assert 'url="wss://demo.ngrok-free.app/ws"' in resp.text


def test_twiml_uses_public_host_override(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PUBLIC_HOST", "override.ngrok-free.app")
    client = TestClient(app)
    resp = client.post("/twiml", headers={"host": "ignored.example.com"})
    assert resp.status_code == 200
    assert 'url="wss://override.ngrok-free.app/ws"' in resp.text


def test_caller_id_gating() -> None:
    assert is_admin_caller("+15551234567", "+15551234567") is True
    assert is_admin_caller("+1 (555) 123-4567", "+15551234567") is True
    assert is_admin_caller("+15559999999", "+15551234567") is False
    assert is_admin_caller("", "+15551234567") is False
    assert is_admin_caller("+15551234567", None) is False


def test_tool_allowlist_admin_vs_public(
    tmp_path: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch
) -> None:
    db_file = tmp_path / "test_voice.db"
    monkeypatch.setenv("DB_PATH", str(db_file))

    # Admin tools work in admin mode
    stats = execute_tool("admin", "get_system_stats")
    assert "cpu_percent" in stats
    assert "memory_percent" in stats

    added = execute_tool("admin", "add_reminder", {"text": "Call mom"})
    assert added["text"] == "Call mom"
    reminders = execute_tool("admin", "list_reminders")
    assert len(reminders) == 1
    assert reminders[0]["text"] == "Call mom"

    task = execute_tool("admin", "log_task", {"text": "Submit hackathon demo"})
    assert task["text"] == "Submit hackathon demo"

    # Public mode can log support tickets
    ticket = execute_tool(
        "public",
        "log_support_ticket",
        {"name": "Asha", "summary": "Need API help", "language": "Hindi"},
    )
    assert ticket["name"] == "Asha"
    assert ticket["language"] == "Hindi"

    # Public mode CANNOT call admin tools
    with pytest.raises(PermissionError):
        execute_tool("public", "get_system_stats")
    with pytest.raises(PermissionError):
        execute_tool("public", "add_reminder", {"text": "hack"})

    # Unknown / shell-like tools are blocked in both modes
    with pytest.raises(PermissionError):
        execute_tool("admin", "run_shell", {"cmd": "whoami"})


def test_tool_schemas_scoped_by_mode() -> None:
    admin_names = {t["function"]["name"] for t in get_tool_schemas("admin")}
    public_names = {t["function"]["name"] for t in get_tool_schemas("public")}
    assert admin_names == {"get_system_stats", "list_reminders", "add_reminder", "log_task"}
    assert public_names == {"log_support_ticket"}


def test_sanitize_for_voice() -> None:
    raw = "**Hello!**\n- Item 1\n- `code` [link](https://example.com)"
    assert sanitize_for_voice(raw) == "Hello! Item 1 code link"
