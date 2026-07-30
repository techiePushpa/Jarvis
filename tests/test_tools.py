import pytest
from app.tools.registry import registry


@pytest.mark.asyncio
async def test_get_system_status():
    outcome = await registry.execute("get_system_status", {})
    assert outcome["ok"] is True
    assert "cpu_percent" in outcome["result"]


@pytest.mark.asyncio
async def test_unknown_tool():
    outcome = await registry.execute("does_not_exist", {})
    assert outcome["ok"] is False
    assert "Unknown tool" in outcome["error"]


@pytest.mark.asyncio
async def test_dangerous_tool_requires_confirmation():
    outcome = await registry.execute("shutdown_system", {})
    assert outcome["needs_confirmation"] is True
    assert outcome["ok"] is False


@pytest.mark.asyncio
async def test_invalid_arguments_rejected():
    outcome = await registry.execute("create_todo", {})  # missing required "task"
    assert outcome["ok"] is False
    assert "Invalid arguments" in outcome["error"]


@pytest.mark.asyncio
async def test_create_and_list_note():
    created = await registry.execute("create_note", {"content": "test note from pytest"})
    assert created["ok"] is True
    listed = await registry.execute("list_notes", {"limit": 5})
    assert listed["ok"] is True
    assert any(n["content"] == "test note from pytest" for n in listed["result"])
