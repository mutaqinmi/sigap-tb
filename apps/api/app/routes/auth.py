from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from core.databases.schemas import UserLogin
from core.databases.engine import get_db
from core.services.auth import (
    COOKIE_SECURE,
    authenticate_user,
    create_access_token,
    get_payload,
    revoke_access_token,
)

router = APIRouter(
    prefix="/auth",
    tags=["auth"],
)

@router.post("/login")
def login(response: Response, credentials: UserLogin, db: Session = Depends(get_db)):
    user = authenticate_user(db, credentials)
    token = create_access_token(user.username)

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
    revoke_access_token(db, payload)
    response.delete_cookie(
        key="access_token",
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
    )

    return {"message": "Logout successful"}
