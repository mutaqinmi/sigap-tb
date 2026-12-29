from fastapi import APIRouter, Depends, Response

from core.databases.models.identity import User
from core.databases.schemas import MeResponse
from core.services.auth import (
    COOKIE_SECURE,
    EXPIRE_MINUTES,
    authenticate_user,
    create_access_token,
    revoke_access_token,
    current_user
)

router = APIRouter(
    prefix="/auth",
    tags=["auth"],
)

@router.post("/login")
def login(response: Response, user: User = Depends(authenticate_user)):
    token = create_access_token(user)

    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        max_age=EXPIRE_MINUTES * 60
    )

    return {"message": "Login successful"}

@router.get("/logout", dependencies=[Depends(revoke_access_token)])
def logout(response: Response):
    response.delete_cookie(
        key="access_token",
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
    )

    return {"message": "Logout successful"}


@router.get("/me", response_model=MeResponse)
def get_current_user(user: User = Depends(current_user)):
    return { "user": user }