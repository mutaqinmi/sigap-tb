import os
import uuid
from collections import OrderedDict
from datetime import datetime, timedelta, timezone
from threading import Lock
from time import monotonic

import jwt
from core.databases.engine import get_db
from core.databases.models import User, UserRole
from core.databases.models.audit import RevokedToken
from core.databases.schemas import UserLogin
from dotenv import load_dotenv
from fastapi import Depends, HTTPException, Request
from fastapi.security import APIKeyCookie
from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.orm import Session

load_dotenv()

SECRET_KEY = os.getenv("JWT_SECRET_KEY")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
EXPIRE_MINUTES = int(os.getenv("EXPIRE_MINUTES", "1200"))
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "true").lower() == "true"

hasher = PasswordHash.recommended()


def unauthorized(detail: str) -> HTTPException:
    return HTTPException(401, detail)


_attempts = OrderedDict()
_throttle_lock = Lock()


def throttle(bucket: str, limit: int = 10):
    """Bound per-worker authentication bursts, including unknown accounts."""
    now = monotonic()
    with _throttle_lock:
        recent = [t for t in _attempts.pop(bucket, []) if now - t < 60]
        _attempts[bucket] = recent
        if len(_attempts) > 4096:
            _attempts.popitem(last=False)
        if len(recent) >= limit:
            raise HTTPException(429, "Too many attempts", headers={"Retry-After": "60"})
        recent.append(now)


def authenticate_user(
    request: Request, credentials: UserLogin, db: Session = Depends(get_db)
) -> User:
    throttle(f"login:{request.client.host if request.client else 'unknown'}", 60)
    throttle(f"account:{credentials.username}")
    user = db.scalars(select(User).where(User.username == credentials.username)).first()
    if (
        user is None
        or not user.is_active
        or user.deleted_at
        or not hasher.verify(credentials.password, user.hashed_password)
    ):
        raise unauthorized("username or password is incorrect")
    return user


def get_payload(
    token: str | None = Depends(APIKeyCookie(name="access_token", auto_error=False)),
    db: Session = Depends(get_db),
) -> dict:
    if not token:
        raise unauthorized("Not authenticated")

    try:
        payload = jwt.decode(
            token, SECRET_KEY, algorithms=[ALGORITHM], options={"require": ["exp", "jti", "sub"]}
        )
        uuid.UUID(payload["sub"])
    except jwt.InvalidTokenError, ValueError, TypeError:
        raise unauthorized("Invalid or expired token")

    if not payload.get("jti") or not payload.get("sub"):
        raise unauthorized("Invalid token payload")

    if db.get(RevokedToken, payload["jti"]) is not None:
        raise unauthorized("Token has been revoked")

    return payload


def revoke_access_token(
    payload: dict = Depends(get_payload), db: Session = Depends(get_db)
) -> None:
    db.add(
        RevokedToken(
            jti=payload["jti"],
            expires_at=datetime.fromtimestamp(payload["exp"], tz=timezone.utc),
        )
    )
    db.commit()


def session_user(payload: dict = Depends(get_payload), db: Session = Depends(get_db)) -> User:
    user = db.get(User, uuid.UUID(payload["sub"]))
    if (
        not user
        or payload.get("ver", 0) != user.session_version
        or not user.is_active
        or user.deleted_at is not None
    ):
        raise unauthorized("Unauthorized")
    if user.role == UserRole.patient:
        user.is_companion = payload.get("is_companion")
    return user


def current_user(user: User = Depends(session_user)) -> User:
    if user.must_change_password:
        raise HTTPException(403, "Password change required")
    if user.role == UserRole.patient and user.is_companion is None:
        raise HTTPException(403, "Patient session confirmation required")
    return user


def require_roles(*allowed_roles: UserRole):
    def role_dependency(user: User = Depends(current_user)) -> User:
        if user.role not in allowed_roles:
            raise HTTPException(403, "Insufficient role")
        return user

    return role_dependency


current_lab_technician = require_roles(UserRole.lab_technician)


def create_access_token(
    user: User, *, is_companion: bool | None = None, expires_at: int | None = None
) -> str:
    payload = {
        "sub": str(user.id),
        "ver": user.session_version,
        "jti": str(uuid.uuid4()),
        "exp": expires_at or datetime.now(timezone.utc) + timedelta(minutes=EXPIRE_MINUTES),
        "is_companion": is_companion,
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
