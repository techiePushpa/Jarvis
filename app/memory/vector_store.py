"""
Semantic memory: stores arbitrary text snippets (facts about the user,
important context) as embeddings in ChromaDB, and retrieves only the
most relevant ones for a given query.
"""
from __future__ import annotations
import uuid
import chromadb
from sentence_transformers import SentenceTransformer

from app.config import settings

_client = chromadb.PersistentClient(path=settings.CHROMA_PATH)
_collection = _client.get_or_create_collection(name="jarvis_memory")
_embedder: SentenceTransformer | None = None


def _get_embedder() -> SentenceTransformer:
    global _embedder
    if _embedder is None:
        _embedder = SentenceTransformer(settings.EMBEDDING_MODEL)
    return _embedder


def add_memory(text: str, metadata: dict | None = None) -> str:
    mem_id = str(uuid.uuid4())
    embedding = _get_embedder().encode([text])[0].tolist()
    _collection.add(
        ids=[mem_id],
        embeddings=[embedding],
        documents=[text],
        metadatas=[metadata or {}],
    )
    return mem_id


def search_memory(query: str, top_k: int = 5) -> list[dict]:
    if _collection.count() == 0:
        return []
    embedding = _get_embedder().encode([query])[0].tolist()
    results = _collection.query(query_embeddings=[embedding], n_results=min(top_k, _collection.count()))
    out = []
    for doc, meta, dist, mem_id in zip(
        results["documents"][0], results["metadatas"][0], results["distances"][0], results["ids"][0]
    ):
        out.append({"id": mem_id, "text": doc, "metadata": meta, "distance": dist})
    return out


def delete_memory(mem_id: str):
    _collection.delete(ids=[mem_id])


def edit_memory(mem_id: str, new_text: str, metadata: dict | None = None):
    delete_memory(mem_id)
    return add_memory(new_text, metadata)
