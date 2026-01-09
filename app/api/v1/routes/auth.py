from __future__ import annotations

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, SecretStr
from sqlalchemy.orm import Session
from sqlalchemy import select
from datetime import datetime, timedelta
import jwt

from app.core.config import settings
from app.db.database import get_db
from app.db.models import Tenant, User

router = APIRouter(prefix="/auth", tags=["auth"])

class LoginIn(BaseModel):
    email: str
    password: SecretStr

class UserOut(BaseModel):
    id: str
    tenant_id: str
    email: str
    role: str

class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut

def _get_or_create_default_tenant(db: Session) -> Tenant:
    slug = "default"
    t = db.execute(select(Tenant).where(Tenant.slug == slug)).scalar_one_or_none()
    if t:
        return t
    t = Tenant(name="Default Tenant", slug=slug)
    db.add(t)
    db.commit()
    db.refresh(t)
    return t

@router.post("/login", response_model=TokenOut)
def login(b: LoginIn, db: Session = Depends(get_db)):
    if not b.email or not b.password.get_secret_value():
        raise HTTPException(status_code=400, detail="Invalid credentials")

    tenant = _get_or_create_default_tenant(db)

    u = db.execute(select(User).where(User.tenant_id == tenant.id, User.email == b.email)).scalar_one_or_none()
    if not u:
        # First user becomes admin (MVP-friendly). Later we harden.
        is_first = db.execute(select(User).where(User.tenant_id == tenant.id)).first() is None
        role = "admin" if is_first else "user"
        u = User(tenant_id=tenant.id, email=b.email, role=role)
        db.add(u)
        db.commit()
        db.refresh(u)

    now = datetime.utcnow()
    exp = now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {
        "sub": str(u.id),
        "tenant_id": str(u.tenant_id),
        "role": u.role,
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
    }
    token = jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {"id": str(u.id), "tenant_id": str(u.tenant_id), "email": u.email, "role": u.role},
    }
