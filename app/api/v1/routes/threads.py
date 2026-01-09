from __future__ import annotations

import uuid
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import select, desc

from app.api.v1.routes.deps import auth_guard
from app.db.database import get_db
from app.db.models import Thread

router = APIRouter(prefix="/threads", tags=["threads"])

class ThreadIn(BaseModel):
    title: str | None = None

class ThreadOut(BaseModel):
    id: str
    title: str
    created_at: str

@router.post("", response_model=ThreadOut)
def create_thread(b: ThreadIn, payload: dict = Depends(auth_guard), db: Session = Depends(get_db)):
    tenant_id = payload.get("tenant_id")
    user_id = payload.get("sub")
    if not tenant_id or not user_id:
        raise HTTPException(status_code=401, detail="Invalid token")

    t = Thread(tenant_id=uuid.UUID(tenant_id), user_id=uuid.UUID(user_id), title=(b.title or "New thread"))
    db.add(t)
    db.commit()
    db.refresh(t)
    return {"id": str(t.id), "title": t.title, "created_at": t.created_at.isoformat()}

@router.get("", response_model=list[ThreadOut])
def list_threads(payload: dict = Depends(auth_guard), db: Session = Depends(get_db)):
    tenant_id = payload.get("tenant_id")
    user_id = payload.get("sub")
    q = select(Thread).where(Thread.tenant_id == uuid.UUID(tenant_id), Thread.user_id == uuid.UUID(user_id)).order_by(desc(Thread.created_at))
    rows = db.execute(q).scalars().all()
    return [{"id": str(r.id), "title": r.title, "created_at": r.created_at.isoformat()} for r in rows]
