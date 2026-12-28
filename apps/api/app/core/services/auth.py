import os
import uuid
from datetime import datetime, timedelta, timezone

import jwt
from dotenv import load_dotenv
from fastapi import Cookie, Depends, HTTPException
from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.databases.engine import get_db
from core.databases.models import User, UserRole
from core.databases.models.audit import RevokedToken
from core.databases.schemas import UserLogin

load_dotenv()

SECRET_KEY = os.getenv("JWT_SECRET_KEY")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
EXPIRE_MINUTES = int(os.getenv("EXPIRE_MINUTES", 1200))
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "true").lower() == "true"

hasher = PasswordHash.recommended()


def unauthorized(detail: str) -> HTTPException:
    return HTTPException(401, detail)


def authenticate_user(credentials: UserLogin, db: Session = Depends(get_db)) -> User:
    user = db.scalars(
        select(User).where(User.username == credentials.username)
    ).first()
    if user is None or not hasher.verify(
        credentials.password, user.hashed_password
    ):
        raise unauthorized("username or password is incorrect")
    return user


def get_payload(
    token: str | None = Cookie(default=None, alias="access_token"),
    db: Session = Depends(get_db),
) -> dict:
    if not token:
        raise unauthorized("Not authenticated")

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.InvalidTokenError:
        raise unauthorized("Invalid or expired token")

    if not payload.get("jti") or not payload.get("sub"):
        raise unauthorized("Invalid token payload")

    if db.get(RevokedToken, payload["jti"]) is not None:
        raise unauthorized("Token has been revoked")

    return payload


def revoke_access_token(payload: dict = Depends(get_payload), db: Session = Depends(get_db)) -> None:
    db.add(
        RevokedToken(
            jti=payload["jti"],
            expires_at=datetime.fromtimestamp(payload["exp"], tz=timezone.utc),
        )
    )
    db.commit()


def current_user(payload: dict = Depends(get_payload), db: Session = Depends(get_db)) -> User:
    user = db.get(User, payload["sub"])
    if not user or not user.is_active or user.deleted_at is not None:
        raise unauthorized("Unauthorized")
    return user


def require_roles(*allowed_roles: UserRole):
    def role_dependency(
        username: str = Depends(current_user),
        db: Session = Depends(get_db),
    ) -> User:
        user = db.scalars(
            select(User).where(
                User.username == username,
                User.is_active.is_(True),
                User.deleted_at.is_(None),
            )
        ).first()
        if user is None:
            raise unauthorized("User not found or inactive")
        if user.role not in allowed_roles:
            raise HTTPException(status_code=403, detail="Insufficient role")
        return user

    return role_dependency

def current_lab_technician(
    username: str = Depends(current_user),
    db: Session = Depends(get_db),
) -> User:
    user = db.scalars(
        select(User).where(
            User.username == username,
            User.is_active.is_(True),
            User.deleted_at.is_(None),
        )
    ).first()
    if user is None:
        raise unauthorized("User not found or inactive")
    if user.role != UserRole.lab_technician:
        raise HTTPException(status_code=403, detail="Laboran role required")
    return user

def create_access_token(user: User) -> str:
    payload = {
        "sub": str(user.id),
        "jti": str(uuid.uuid4()),
        "exp": datetime.now(timezone.utc) + timedelta(minutes=EXPIRE_MINUTES),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
