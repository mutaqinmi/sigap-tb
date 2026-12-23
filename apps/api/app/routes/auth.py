from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session
from sqlalchemy import select
from datetime import datetime, timezone
from core.databases.models.audit import RevokedToken
from core.databases.schemas import UserLogin
from core.databases.models import User
from core.databases.engine import get_db
from core.services.auth import (
    COOKIE_SECURE,
    create_access_token,
    get_payload,
    hasher,
    unauthorized,
)

router = APIRouter(
    prefix="/auth",
    tags=["auth"],
)

@router.post("/login")
def login(response: Response, credentials: UserLogin, db: Session = Depends(get_db)):
    user = db.scalars(select(User).where(User.username == credentials.username)).first()

    if not user or not hasher.verify(credentials.password, user.hashed_password):
        raise unauthorized("username or password is incorrect")
    
    token = create_access_token(credentials.username)

    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        max_age=3600
    )

    return {"message": "Login successful"}

@router.get("/logout")
def logout(
    response: Response,
    payload: dict = Depends(get_payload),
    db: Session = Depends(get_db),
):
    db.add(
        RevokedToken(
            jti=payload["jti"],
            expires_at=datetime.fromtimestamp(payload["exp"], tz=timezone.utc),
        )
    )
    db.commit()
    response.delete_cookie(
        key="access_token",
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
    )

    return {"message": "Logout successful"}
