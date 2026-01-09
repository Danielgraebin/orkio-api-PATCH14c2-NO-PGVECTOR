from __future__ import annotations

import uuid
from fastapi import APIRouter, Depends, HTTPException, Header
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import select, desc

from app.api.v1.routes.deps import auth_guard
from app.db.database import get_db
from app.db.models import Message, Thread, Chunk, Document
from app.services.openai_service import chat_completion, embed

router = APIRouter(prefix="/messages", tags=["messages"])

class MessageIn(BaseModel):
    thread_id: str
    message: str

class Citation(BaseModel):
    document_id: str
    filename: str
    chunk_id: str
    snippet: str
    score: float

class MessageOut(BaseModel):
    assistant: str
    citations: list[Citation] = []

def _cosine(a: list[float], b: list[float]) -> float:
    # Returns cosine similarity in [-1, 1]
    if not a or not b or len(a) != len(b):
        return -1.0
    dot = 0.0
    na = 0.0
    nb = 0.0
    for x, y in zip(a, b):
        dot += x * y
        na += x * x
        nb += y * y
    if na <= 0.0 or nb <= 0.0:
        return -1.0
    return dot / ((na ** 0.5) * (nb ** 0.5))


def _retrieve(db: Session, tenant_id: uuid.UUID, query: str, k: int = 5):
    """Portable MVP retrieval.

    We store embeddings as JSON and compute cosine similarity in Python.
    This avoids requiring pgvector extension in managed Postgres.
    """
    q_emb = embed([query])[0]

    # Keep it bounded: for MVP we can scan recent chunks per tenant.
    stmt = (
        select(Chunk, Document)
        .join(Document, Document.id == Chunk.document_id)
        .where(Chunk.tenant_id == tenant_id, Document.status == "processed")
        .order_by(desc(Chunk.created_at))
        .limit(500)
    )
    rows = db.execute(stmt).all()

    scored = []
    for (chunk, doc) in rows:
        emb = chunk.embedding
        if not isinstance(emb, list):
            continue
        score = _cosine(q_emb, emb)
        scored.append((score, chunk, doc))

    scored.sort(key=lambda x: x[0], reverse=True)
    top = scored[:k]

    out = []
    for score, chunk, doc in top:
        out.append({
            "document_id": str(doc.id),
            "filename": doc.filename,
            "chunk_id": str(chunk.id),
            "score": float(score),
            "snippet": (chunk.text[:280] + ("…" if len(chunk.text) > 280 else "")),
        })
    return out

@router.post("", response_model=MessageOut)
def send_message(
    b: MessageIn,
    payload: dict = Depends(auth_guard),
    db: Session = Depends(get_db),
    x_orkio_rag: str | None = Header(None, alias="X-Orkio-RAG"),
):
    tenant_id = payload.get("tenant_id")
    user_id = payload.get("sub")
    if not tenant_id or not user_id:
        raise HTTPException(status_code=401, detail="Invalid token")

    if not b.message or not b.message.strip():
        raise HTTPException(status_code=400, detail="Empty message")

    tid = uuid.UUID(b.thread_id)
    t = db.execute(select(Thread).where(Thread.id == tid, Thread.tenant_id == uuid.UUID(tenant_id))).scalar_one_or_none()
    if not t:
        raise HTTPException(status_code=404, detail="Thread not found")

    # persist user message
    db.add(Message(tenant_id=uuid.UUID(tenant_id), thread_id=tid, role="user", content=b.message.strip()))
    db.commit()

    # history
    hist = db.execute(
        select(Message).where(Message.thread_id == tid, Message.tenant_id == uuid.UUID(tenant_id)).order_by(Message.created_at.asc()).limit(30)
    ).scalars().all()
    msgs = [{"role": m.role, "content": m.content} for m in hist]

    citations = []
    context = ""
    if x_orkio_rag and x_orkio_rag.strip() in ("1", "true", "yes", "on"):
        try:
            hits = _retrieve(db, uuid.UUID(tenant_id), b.message.strip(), k=5)
            if hits:
                context = "\n\n".join([f"[{i+1}] {h['text']}" for i,h in enumerate(hits)])
                citations = [{"document_id": h["document_id"], "filename": h["filename"], "chunk_id": h["chunk_id"], "snippet": h["snippet"], "score": h["score"]} for h in hits]
        except Exception:
            # retrieval is best-effort
            pass

    if context:
        msgs = [{"role":"system","content":"Use the provided context when helpful. If not relevant, ignore it."},
                {"role":"system","content":"CONTEXT:\n" + context}] + msgs

    answer = chat_completion(msgs)

    db.add(Message(tenant_id=uuid.UUID(tenant_id), thread_id=tid, role="assistant", content=answer))
    db.commit()

    return {"assistant": answer, "citations": citations}
