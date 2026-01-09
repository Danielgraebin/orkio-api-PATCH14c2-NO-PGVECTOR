from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.db.database import engine, Base
from app.core.config import settings
from app.db import models  # noqa: F401


def _try_exec(conn, sql: str):
    try:
        conn.execute(text(sql))
    except Exception:
        # Some managed Postgres (including Railway) may block CREATE EXTENSION
        # or may not have pgvector installed. We keep the app running anyway.
        return


def init_db():
    if not settings.AUTO_MIGRATE:
        return

    with engine.begin() as conn:
        # Best-effort extensions (safe to ignore failures)
        _try_exec(conn, 'CREATE EXTENSION IF NOT EXISTS "uuid-ossp";')    # tables
    Base.metadata.create_all(bind=engine)
