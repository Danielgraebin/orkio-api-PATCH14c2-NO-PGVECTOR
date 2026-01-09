from fastapi import APIRouter, HTTPException
from app.core.config import settings

router = APIRouter(prefix="/openai", tags=["openai"])

@router.get("/ping")
def ping():
    if not settings.OPENAI_API_KEY:
        raise HTTPException(status_code=500, detail="OPENAI_API_KEY not configured")
    return {"ok": True, "model": settings.OPENAI_MODEL, "embedding_model": settings.OPENAI_EMBEDDING_MODEL}
