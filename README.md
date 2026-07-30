# Jarvis (Phase 1: Core Assistant)

A local-first AI assistant with real tool-calling, memory, and RAG. This is
**Phase 1** of a larger roadmap — see [What's not here yet](#whats-not-here-yet)
for voice and vision, which are substantial subsystems best built (and tested)
as their own follow-up phases rather than bolted on half-working.

## What's actually working here

- **Chat with tool use**: FastAPI backend, Ollama or any OpenAI-compatible API
  as the LLM, a real tool-calling loop (not a mock).
- **10+ working tools**: system status, process list, open apps, file search
  /read/rename/move, notes, TODOs, reminders, web search, weather, Wikipedia.
- **Safety layer**: dangerous tools (`shutdown_system`, `restart_system`,
  `delete_file`, `run_shell_command`) require an explicit confirmation
  round-trip before they execute. All tool calls are schema-validated and
  written to an audit log (SQLite).
- **Memory**: short-term (per-session SQLite history) + long-term semantic
  memory (ChromaDB + sentence-transformers), searchable and deletable via API.
- **RAG**: upload a PDF/DOCX/TXT/MD, it's chunked + embedded + retrievable;
  relevant excerpts are automatically pulled into context when you ask
  related questions.
- **Streamlit UI**: chat, document upload, new-session button, confirmation
  buttons for dangerous actions.
- **Tests**: pytest suite covering the tool registry (validation, dangerous-tool
  gating, execution).
- **Docker**: `docker-compose up` runs Ollama + backend + frontend together.

## Architecture

```
frontend/streamlit_app.py  <-- chat UI, talks to backend over HTTP
        |
        v
app/main.py (FastAPI)      <-- /chat, /chat/confirm, /memory, /documents
        |
        v
app/orchestrator.py        <-- builds context (memory + RAG + history),
        |                       runs the tool-calling loop
        v
app/llm/client.py          <-- Ollama or OpenAI-compatible backend
        |
        v
app/tools/registry.py      <-- schema validation, permission checks, audit log
   ├── system_tools.py
   ├── file_tools.py
   ├── note_tools.py
   └── web_tools.py

app/memory/db.py           <-- SQLite: conversation history, notes, todos, audit log
app/memory/vector_store.py <-- ChromaDB: semantic long-term memory
app/rag/pipeline.py        <-- ChromaDB: document chunks for RAG
```

**Why a loop instead of LangGraph/CrewAI:** with one assistant and one shared
tool registry, a straightforward "call LLM → execute tool calls → feed results
back → repeat" loop is easier to read, debug, and unit test than a graph
framework. It's also a smaller dependency surface. If/when you add genuinely
independent specialist agents (e.g., a vision agent with its own prompt and
memory that the planner delegates to), migrating `orchestrator.py`'s loop into
LangGraph nodes is straightforward — the tool registry and memory layer
underneath don't need to change.

## Setup

```bash
cd jarvis
cp .env.example .env

# Option A: local Ollama
ollama serve                  # in one terminal
ollama pull llama3.1
./run_dev.sh                  # backend on :8000, UI on :8501

# Option B: Docker (backend + frontend + Ollama container)
docker-compose up --build
docker exec -it jarvis-ollama-1 ollama pull llama3.1

# Option C: OpenAI-compatible API instead of local
# edit .env: LLM_PROVIDER=openai, OPENAI_API_KEY=..., OPENAI_MODEL=...
```

Open http://localhost:8501.

## Running tests

```bash
pytest
```

## Try it

- "What's my CPU and memory usage?"
- "Make a note: renew car insurance in September"
- "What's the weather in Hyderabad?"
- "Search my Downloads folder for anything with 'invoice' in the name"
- "Delete /tmp/scratch.txt" → will pause and ask you to confirm first
- Upload a PDF in the sidebar, then ask "what does this document say about X?"

## What's not here yet

These are real, substantial subsystems, not small additions — each deserves
its own build-and-test pass:

- **Voice**: streaming STT (Faster-Whisper), TTS (Piper/Coqui), wake word,
  push-to-talk, audio device selection, barge-in/interruption handling.
- **Vision**: OCR, object detection, image captioning, screenshot/UI analysis,
  handwriting recognition, wiring a vision-capable model into the tool loop.
- **Multi-agent orchestration**: today it's a single planner+tool loop; a true
  Planner → Memory Agent → Vision Agent → Tool Agent → Reasoning Agent →
  Response Agent graph (LangGraph) is the natural next step once there are
  agents with genuinely distinct responsibilities and prompts.
- **Desktop automation** beyond opening apps/shell: brightness/volume control,
  lock/sleep, richer OS integration (platform-specific).
- **Full production polish**: streaming token-by-token responses in the UI,
  auth, structured request tracing/dashboards, packaged installers.

Tell me which of these you want next and I'll build that phase the same way —
real, runnable code, not stubs.
