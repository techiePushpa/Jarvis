"""
Tool registry: every tool registers itself with a JSON schema, a handler
function, and a `dangerous` flag. The registry validates arguments before
execution and enforces confirmation for dangerous tools.
"""
from __future__ import annotations
import inspect
import time
from dataclasses import dataclass
from typing import Any, Callable, Awaitable

from jsonschema import validate, ValidationError

from app.config import settings
from app.logging_config import get_logger, log_extra

logger = get_logger("jarvis.tools")


@dataclass
class Tool:
    name: str
    description: str
    parameters: dict  # JSON schema
    handler: Callable[..., Awaitable[Any]]
    dangerous: bool = False

    def to_llm_schema(self) -> dict:
        """Format for Ollama / OpenAI function-calling."""
        return {
            "name": self.name,
            "description": self.description,
            "parameters": self.parameters,
        }


class ToolRegistry:
    def __init__(self):
        self._tools: dict[str, Tool] = {}

    def register(self, name: str, description: str, parameters: dict, dangerous: bool = False):
        def decorator(fn):
            if not inspect.iscoroutinefunction(fn):
                raise TypeError(f"Tool handler '{name}' must be an async function")
            self._tools[name] = Tool(
                name=name,
                description=description,
                parameters=parameters,
                handler=fn,
                dangerous=dangerous,
            )
            return fn
        return decorator

    def get(self, name: str) -> Tool | None:
        return self._tools.get(name)

    def all_schemas(self) -> list[dict]:
        return [t.to_llm_schema() for t in self._tools.values()]

    def is_dangerous(self, name: str) -> bool:
        t = self._tools.get(name)
        return bool(t and t.dangerous)

    async def execute(self, name: str, arguments: dict, confirmed: bool = False) -> dict:
        """
        Validates arguments against the tool's schema, checks permissions
        for dangerous tools, executes, and logs everything.
        Returns: {"ok": bool, "result": Any, "error": str|None, "needs_confirmation": bool}
        """
        start = time.monotonic()
        tool = self._tools.get(name)
        if tool is None:
            log_extra(logger, "error", "unknown_tool", tool=name)
            return {"ok": False, "result": None, "error": f"Unknown tool: {name}", "needs_confirmation": False}

        try:
            validate(instance=arguments, schema=tool.parameters)
        except ValidationError as e:
            log_extra(logger, "warning", "tool_validation_failed", tool=name, error=str(e))
            return {"ok": False, "result": None, "error": f"Invalid arguments: {e.message}", "needs_confirmation": False}

        if tool.dangerous and not confirmed:
            log_extra(logger, "info", "tool_needs_confirmation", tool=name, arguments=arguments)
            return {
                "ok": False,
                "result": None,
                "error": None,
                "needs_confirmation": True,
                "message": f"'{name}' is a sensitive action and requires explicit confirmation before running.",
            }

        try:
            result = await tool.handler(**arguments)
            elapsed_ms = round((time.monotonic() - start) * 1000, 2)
            log_extra(logger, "info", "tool_executed", tool=name, arguments=arguments, latency_ms=elapsed_ms)
            return {"ok": True, "result": result, "error": None, "needs_confirmation": False}
        except Exception as e:
            log_extra(logger, "error", "tool_execution_failed", tool=name, error=str(e))
            return {"ok": False, "result": None, "error": str(e), "needs_confirmation": False}


registry = ToolRegistry()

# Import tool modules so their @registry.register decorators run.
from app.tools import system_tools, file_tools, note_tools, web_tools  # noqa: E402,F401
