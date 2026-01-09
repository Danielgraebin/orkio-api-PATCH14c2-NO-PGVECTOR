from __future__ import annotations

from fastapi import APIRouter
from .threads import router as threads_router
from .messages import router as messages_router

# Backward-compatible alias: /agents/threads and /agents/messages
router = APIRouter(prefix="/agents", tags=["agents"])

# mount subrouters with same handlers
router.include_router(threads_router, prefix="/threads")
router.include_router(messages_router, prefix="/messages")
