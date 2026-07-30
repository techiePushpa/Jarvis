"""
Unified LLM client. Supports:
  - Ollama (local models: llama3, qwen, mistral, gemma, ...)
  - Any OpenAI-compatible chat completions endpoint

Both paths expose the same interface: chat(messages, tools) -> LLMResponse
so the rest of the app never needs to know which backend is active.
"""
from __future__ import annotations
import json
from dataclasses import dataclass, field
from typing import Any

import httpx

from app.config import settings
from app.logging_config import get_logger, log_extra

logger = get_logger("jarvis.llm")


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict


@dataclass
class LLMResponse:
    content: str
    tool_calls: list[ToolCall] = field(default_factory=list)
    raw: dict = field(default_factory=dict)


class LLMClient:
    def __init__(self, provider: str | None = None):
        self.provider = provider or settings.LLM_PROVIDER

    async def chat(self, messages: list[dict], tools: list[dict] | None = None) -> LLMResponse:
        if self.provider == "ollama":
            return await self._chat_ollama(messages, tools)
        elif self.provider == "openai":
            return await self._chat_openai(messages, tools)
        else:
            raise ValueError(f"Unknown LLM_PROVIDER: {self.provider}")

    # ------------------------------------------------------------------
    # Ollama backend
    # ------------------------------------------------------------------
    async def _chat_ollama(self, messages: list[dict], tools: list[dict] | None) -> LLMResponse:
        url = f"{settings.OLLAMA_HOST}/api/chat"
        payload = {
            "model": settings.MODEL_NAME,
            "messages": messages,
            "stream": False,
        }
        if tools:
            payload["tools"] = tools

        async with httpx.AsyncClient(timeout=120) as client:
            try:
                resp = await client.post(url, json=payload)
                resp.raise_for_status()
            except httpx.HTTPError as e:
                log_extra(logger, "error", "ollama_request_failed", error=str(e))
                raise RuntimeError(
                    f"Could not reach Ollama at {settings.OLLAMA_HOST}. "
                    "Is `ollama serve` running and is the model pulled? "
                    f"Original error: {e}"
                )
            data = resp.json()

        msg = data.get("message", {})
        tool_calls = []
        for i, tc in enumerate(msg.get("tool_calls", []) or []):
            fn = tc.get("function", {})
            args = fn.get("arguments", {})
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except json.JSONDecodeError:
                    args = {}
            tool_calls.append(ToolCall(id=str(i), name=fn.get("name", ""), arguments=args))

        return LLMResponse(content=msg.get("content", "") or "", tool_calls=tool_calls, raw=data)

    # ------------------------------------------------------------------
    # OpenAI-compatible backend
    # ------------------------------------------------------------------
    async def _chat_openai(self, messages: list[dict], tools: list[dict] | None) -> LLMResponse:
        url = f"{settings.OPENAI_BASE_URL}/chat/completions"
        headers = {"Authorization": f"Bearer {settings.OPENAI_API_KEY}"}
        payload: dict[str, Any] = {
            "model": settings.OPENAI_MODEL,
            "messages": messages,
        }
        if tools:
            payload["tools"] = [{"type": "function", "function": t} for t in tools]
            payload["tool_choice"] = "auto"

        async with httpx.AsyncClient(timeout=120) as client:
            try:
                resp = await client.post(url, json=payload, headers=headers)
                resp.raise_for_status()
            except httpx.HTTPError as e:
                log_extra(logger, "error", "openai_request_failed", error=str(e))
                raise RuntimeError(f"OpenAI-compatible API call failed: {e}")
            data = resp.json()

        choice = data["choices"][0]["message"]
        tool_calls = []
        for tc in choice.get("tool_calls", []) or []:
            fn = tc.get("function", {})
            try:
                args = json.loads(fn.get("arguments", "{}"))
            except json.JSONDecodeError:
                args = {}
            tool_calls.append(ToolCall(id=tc.get("id", ""), name=fn.get("name", ""), arguments=args))

        return LLMResponse(content=choice.get("content") or "", tool_calls=tool_calls, raw=data)


llm_client = LLMClient()
