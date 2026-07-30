from __future__ import annotations
import shutil
import uuid
from pathlib import Path

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.orchestrator import handle_message
from app.memory import vector_store
from app.rag import pipeline as rag_pipeline
from app.config import settings
from app.logging_config import get_logger

logger = get_logger("jarvis.api")

app = FastAPI(title="Jarvis", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    session_id: str = "default"
    message: str


class ConfirmRequest(BaseModel):
    session_id: str = "default"
    tool_name: str
    arguments: dict
    approve: bool


class MemoryRequest(BaseModel):
    text: str
    metadata: dict = {}


@app.get("/health")
async def health():
    return {"status": "ok", "provider": settings.LLM_PROVIDER, "model": settings.MODEL_NAME}


@app.post("/chat")
async def chat(req: ChatRequest):
    try:
        result = await handle_message(req.session_id, req.message)
    except RuntimeError as e:
        # e.g. Ollama unreachable
        raise HTTPException(status_code=503, detail=str(e))

    return {
        "reply": result.reply,
        "needs_confirmation": result.pending_confirmation is not None,
        "pending_confirmation": (
            {
                "tool_name": result.pending_confirmation.tool_name,
                "arguments": result.pending_confirmation.arguments,
                "message": result.pending_confirmation.message,
            }
            if result.pending_confirmation
            else None
        ),
        "tool_trace": result.tool_trace,
    }


@app.post("/chat/confirm")
async def confirm(req: ConfirmRequest):
    """User approves or rejects a pending dangerous tool call."""
    if not req.approve:
        return {"reply": f"Okay, I won't run '{req.tool_name}'."}

    result = await handle_message(
        req.session_id,
        user_input=f"(confirmed) go ahead with {req.tool_name}",
        confirmed_tool=req.tool_name,
        confirmed_arguments=req.arguments,
    )
    return {"reply": result.reply, "tool_trace": result.tool_trace}


@app.post("/memory")
async def add_memory(req: MemoryRequest):
    mem_id = vector_store.add_memory(req.text, req.metadata)
    return {"id": mem_id}


@app.get("/memory/search")
async def search_memory(query: str, top_k: int = 5):
    return {"results": vector_store.search_memory(query, top_k)}


@app.delete("/memory/{mem_id}")
async def delete_memory(mem_id: str):
    vector_store.delete_memory(mem_id)
    return {"deleted": mem_id}


@app.post("/documents/upload")
async def upload_document(file: UploadFile = File(...)):
    dest_dir = Path(settings.DATA_PATH) / "uploads"
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest_path = dest_dir / f"{uuid.uuid4().hex}_{file.filename}"
    with dest_path.open("wb") as f:
        shutil.copyfileobj(file.file, f)

    try:
        result = rag_pipeline.ingest_document(str(dest_path))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return result


@app.get("/documents/search")
async def search_documents(query: str, top_k: int = 4):
    return {"results": rag_pipeline.query_documents(query, top_k)}
