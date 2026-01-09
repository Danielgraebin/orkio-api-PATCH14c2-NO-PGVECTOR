from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.db.init_db import init_db

from app.api.v1.routes.auth import router as auth_router
from app.api.v1.routes.threads import router as threads_router
from app.api.v1.routes.messages import router as messages_router
from app.api.v1.routes.knowledge import router as knowledge_router
from app.api.v1.routes.agents import router as agents_router
from app.api.v1.routes.openai_proxy import router as openai_router

app = FastAPI(title=settings.APP_NAME)

# CORS
origins = ["*"] if settings.ALLOWED_ORIGINS == "*" else [o.strip() for o in settings.ALLOWED_ORIGINS.split(",") if o.strip()]
allow_credentials = False if settings.ALLOWED_ORIGINS == "*" else True

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def _startup():
    # Auto-create extensions & tables (MVP). Later we migrate to Alembic.
    init_db()

@app.get("/")
def root():
    return {"ok": True, "service": settings.APP_NAME}

@app.get("/api/v1/health")
def health():
    return {"ok": True}

app.include_router(auth_router, prefix="/api/v1")
app.include_router(threads_router, prefix="/api/v1")
app.include_router(messages_router, prefix="/api/v1")
app.include_router(knowledge_router, prefix="/api/v1")
app.include_router(agents_router, prefix="/api/v1")  # aliases
app.include_router(openai_router, prefix="/api/v1")
