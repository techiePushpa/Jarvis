"""
The orchestrator is Jarvis's "brain loop":

  1. Pull relevant long-term memory + recent conversation history
  2. Optionally pull RAG context if the user is asking about ingested docs
  3. Call the LLM with tool schemas
  4. If the model requests tool calls:
       - dangerous tools -> surface a confirmation request to the caller
       - safe tools -> execute, feed results back, loop
  5. Return the final natural-language response

This is intentionally a straightforward loop rather than a full graph
framework (LangGraph/CrewAI) -- for a single assistant with a shared tool
set, a loop is easier to reason about, debug, and extend. If you later add
genuinely distinct specialist agents (e.g. a separate vision agent with its
own prompt and memory), migrating this loop into LangGraph nodes is a
natural next step; the tool registry and memory layer underneath don't
need to change.
"""
from __future__ import annotations
from dataclasses import dataclass, field

from app.llm.client import llm_client, LLMResponse
from app.tools.registry import registry
from app.memory.db import add_message, get_recent_messages, log_audit
from app.memory import vector_store
from app.rag import pipeline as rag_pipeline
from app.config import settings
from app.logging_config import get_logger, log_extra

logger = get_logger("jarvis.orchestrator")

SYSTEM_PROMPT = """You are Jarvis, a helpful local-first AI assistant.
You can call tools to check the system, manage files, take notes, set reminders,
search the web, and check the weather. Use tools when they'd give a better answer
than guessing. Some tools are sensitive (shutting down the PC, deleting files,
running shell commands) — if you call one of these, expect that it may come back
asking for the user's confirmation first; explain clearly what you're about to do.
Be concise, direct, and honest about uncertainty."""


@dataclass
class PendingConfirmation:
    tool_name: str
    arguments: dict
    message: str


@dataclass
class ChatResult:
    reply: str
    pending_confirmation: PendingConfirmation | None = None
    tool_trace: list[dict] = field(default_factory=list)


def _build_messages(session_id: str, user_input: str) -> list[dict]:
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    # Long-term semantic memory relevant to this message
    memories = vector_store.search_memory(user_input, top_k=3)
    if memories:
        mem_text = "\n".join(f"- {m['text']}" for m in memories)
        messages.append({"role": "system", "content": f"Relevant things you remember about the user:\n{mem_text}"})

    # RAG context from ingested documents, if any look relevant
    doc_hits = rag_pipeline.query_documents(user_input, top_k=3)
    if doc_hits:
        doc_text = "\n\n".join(f"[{h['source']}] {h['text'][:500]}" for h in doc_hits)
        messages.append({"role": "system", "content": f"Relevant excerpts from the user's documents:\n{doc_text}"})

    # Short-term conversation history
    messages.extend(get_recent_messages(session_id, limit=20))
    messages.append({"role": "user", "content": user_input})
    return messages


async def handle_message(
    session_id: str,
    user_input: str,
    confirmed_tool: str | None = None,
    confirmed_arguments: dict | None = None,
) -> ChatResult:
    """
    Main entry point. If the caller is re-submitting after a confirmation
    prompt, pass confirmed_tool/confirmed_arguments so that specific tool
    executes with confirmed=True.
    """
    add_message(session_id, "user", user_input)
    messages = _build_messages(session_id, user_input)
    tool_schemas = registry.all_schemas()
    tool_trace: list[dict] = []

    for hop in range(settings.MAX_TOOL_HOPS):
        response: LLMResponse = await llm_client.chat(messages, tools=tool_schemas)

        if not response.tool_calls:
            add_message(session_id, "assistant", response.content)
            return ChatResult(reply=response.content, tool_trace=tool_trace)

        messages.append({"role": "assistant", "content": response.content, "tool_calls": response.tool_calls})

        for call in response.tool_calls:
            is_confirmed = confirmed_tool == call.name and confirmed_arguments == call.arguments
            outcome = await registry.execute(call.name, call.arguments, confirmed=is_confirmed)

            if outcome["needs_confirmation"]:
                return ChatResult(
                    reply=outcome["message"],
                    pending_confirmation=PendingConfirmation(
                        tool_name=call.name, arguments=call.arguments, message=outcome["message"]
                    ),
                    tool_trace=tool_trace,
                )

            log_audit(call.name, call.arguments, str(outcome.get("result") or outcome.get("error")), is_confirmed)
            tool_trace.append({"tool": call.name, "arguments": call.arguments, "outcome": outcome})

            tool_result_text = str(outcome["result"]) if outcome["ok"] else f"ERROR: {outcome['error']}"
            messages.append({"role": "tool", "name": call.name, "content": tool_result_text})

    # Hit max hops without a final answer
    fallback = "I made several tool calls but couldn't reach a final answer. Could you rephrase or narrow the request?"
    add_message(session_id, "assistant", fallback)
    log_extra(logger, "warning", "max_tool_hops_reached", session_id=session_id)
    return ChatResult(reply=fallback, tool_trace=tool_trace)
