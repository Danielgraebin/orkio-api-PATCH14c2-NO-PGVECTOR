from __future__ import annotations

import uuid
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import select, desc

from app.api.v1.routes.deps import auth_guard
from app.db.database import get_db
from app.db.models import Document, Chunk
from app.services.text_utils import extract_text, chunk_text
from app.services.openai_service import embed

router = APIRouter(prefix="/knowledge", tags=["knowledge"])

class DocumentOut(BaseModel):
    id: str
    filename: str
    status: str
    created_at: str

@router.post("/upload")
async def upload(file: UploadFile = File(...), payload: dict = Depends(auth_guard), db: Session = Depends(get_db)):
    tenant_id = payload.get("tenant_id")
    user_id = payload.get("sub")
    if not tenant_id or not user_id:
        raise HTTPException(status_code=401, detail="Invalid token")

    data = await file.read()
    doc = Document(
        tenant_id=uuid.UUID(tenant_id),
        uploaded_by=uuid.UUID(user_id),
        filename=file.filename or "file",
        mime_type=file.content_type or "application/octet-stream",
        bytes=len(data),
        status="uploaded",
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    try:
        text = extract_text(doc.filename, doc.mime_type, data)
        chunks = chunk_text(text)
        if not chunks:
            doc.status = "failed"
            db.commit()
            raise HTTPException(status_code=400, detail="No text extracted from document")

        # embeddings in batches
        embeddings = []
        B = 64
        for i in range(0, len(chunks), B):
            embeddings.extend(embed(chunks[i:i+B]))

        for idx, (ch, emb) in enumerate(zip(chunks, embeddings)):
            db.add(Chunk(
                tenant_id=uuid.UUID(tenant_id),
                document_id=doc.id,
                chunk_index=idx,
                text=ch,
                embedding=emb,
                meta={"filename": doc.filename},
            ))
        doc.status = "processed"
        db.commit()
    except HTTPException:
        raise
    except Exception as e:
        doc.status = "failed"
        db.commit()
        raise HTTPException(status_code=500, detail=f"Processing failed: {str(e)[:300]}")

    return {"document_id": str(doc.id), "status": doc.status, "chunks": len(chunks)}

@router.get("/documents", response_model=list[DocumentOut])
def list_documents(payload: dict = Depends(auth_guard), db: Session = Depends(get_db)):
    tenant_id = payload.get("tenant_id")
    q = select(Document).where(Document.tenant_id == uuid.UUID(tenant_id)).order_by(desc(Document.created_at))
    rows = db.execute(q).scalars().all()
    return [{"id": str(r.id), "filename": r.filename, "status": r.status, "created_at": r.created_at.isoformat()} for r in rows]
