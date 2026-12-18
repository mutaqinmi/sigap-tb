import os
import uuid
from datetime import datetime, timedelta, timezone

import jwt
from dotenv import load_dotenv
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from pwdlib import PasswordHash

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
EXPIRE_MINUTES = int(os.getenv("EXPIRE_MINUTES", 1200))

hasher = PasswordHash.recommended()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

# Dummy user for analyst access without a database.
users = {"analyst": hasher.hash("chelymeyy")}
revoked_tokens: set[str] = set()


def unauthorized(detail: str) -> HTTPException:
    return HTTPException(401, detail, headers={"WWW-Authenticate": "Bearer"})


def get_payload(token: str = Depends(oauth2_scheme)) -> dict:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.InvalidTokenError:
        raise unauthorized("Token tidak valid atau kedaluwarsa")
    if not payload.get("jti") or not payload.get("sub"):
        raise unauthorized("Token tidak valid atau kedaluwarsa")
    if payload["jti"] in revoked_tokens:
        raise unauthorized("Token sudah logout")
    return payload


def current_user(payload: dict = Depends(get_payload)) -> str:
    return payload["sub"]


def create_access_token(username: str) -> str:
    payload = {
        "sub": username,
        "jti": str(uuid.uuid4()),
        "exp": datetime.now(timezone.utc) + timedelta(minutes=EXPIRE_MINUTES),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
