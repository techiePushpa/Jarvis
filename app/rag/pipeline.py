"""
Retrieval-Augmented Generation pipeline for local documents (PDF, DOCX, TXT, MD).
"""
from __future__ import annotations
from pathlib import Path
import chromadb
from sentence_transformers import SentenceTransformer

from app.config import settings

_client = chromadb.PersistentClient(path=settings.CHROMA_PATH)
_collection = _client.get_or_create_collection(name="jarvis_documents")
_embedder: SentenceTransformer | None = None


def _get_embedder() -> SentenceTransformer:
    global _embedder
    if _embedder is None:
        _embedder = SentenceTransformer(settings.EMBEDDING_MODEL)
    return _embedder


def _load_text(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix in (".txt", ".md"):
        return path.read_text(errors="ignore")
    elif suffix == ".pdf":
        from pypdf import PdfReader
        reader = PdfReader(str(path))
        return "\n".join((page.extract_text() or "") for page in reader.pages)
    elif suffix == ".docx":
        import docx
        d = docx.Document(str(path))
        return "\n".join(p.text for p in d.paragraphs)
    else:
        raise ValueError(f"Unsupported file type: {suffix}")


def _chunk(text: str, chunk_size: int = 800, overlap: int = 100) -> list[str]:
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start = end - overlap
    return [c.strip() for c in chunks if c.strip()]


def ingest_document(path: str) -> dict:
    p = Path(path).expanduser()
    if not p.exists():
        raise FileNotFoundError(f"File not found: {path}")

    text = _load_text(p)
    chunks = _chunk(text)
    if not chunks:
        return {"ingested_chunks": 0, "source": str(p)}

    embeddings = _get_embedder().encode(chunks).tolist()
    ids = [f"{p.name}-{i}" for i in range(len(chunks))]
    metadatas = [{"source": str(p), "chunk_index": i} for i in range(len(chunks))]

    _collection.upsert(ids=ids, embeddings=embeddings, documents=chunks, metadatas=metadatas)
    return {"ingested_chunks": len(chunks), "source": str(p)}


def query_documents(query: str, top_k: int = 4) -> list[dict]:
    if _collection.count() == 0:
        return []
    embedding = _get_embedder().encode([query])[0].tolist()
    results = _collection.query(query_embeddings=[embedding], n_results=min(top_k, _collection.count()))
    out = []
    for doc, meta, dist in zip(results["documents"][0], results["metadatas"][0], results["distances"][0]):
        out.append({"text": doc, "source": meta.get("source"), "chunk_index": meta.get("chunk_index"), "distance": dist})
    return out
