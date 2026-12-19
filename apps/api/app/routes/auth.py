from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm

from core.services.auth import (
    create_access_token,
    get_payload,
    hasher,
    revoked_tokens,
    unauthorized,
    users,
)

router = APIRouter(
    prefix="/auth",
    tags=["auth"],
)

@router.post("/login")
def login(form: OAuth2PasswordRequestForm = Depends()):
    hashed = users.get(form.username)
    if not hashed or not hasher.verify(form.password, hashed):
        raise unauthorized("Username atau password salah")
    token = create_access_token(form.username)
    return {"access_token": token, "token_type": "bearer"}

@router.post("/logout")
def logout(payload: dict = Depends(get_payload)):
    revoked_tokens.add(payload["jti"])
    return {"message": "Logout berhasil"}
