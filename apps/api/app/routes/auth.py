from datetime import UTC, datetime

from core.databases.engine import get_db
from core.databases.models import Cluster, UserRole
from core.databases.models.identity import User
from core.databases.schemas import MeResponse
from core.services.auth import (
    COOKIE_SECURE,
    EXPIRE_MINUTES,
    authenticate_user,
    create_access_token,
    get_payload,
    revoke_access_token,
    session_user,
)
from core.services.patient_access import accessible_patients
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, StrictBool
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

router = APIRouter(
    prefix="/auth",
    tags=["auth"],
)


class Message(BaseModel):
    message: str


class LoginResponse(Message):
    must_change_password: bool


@router.post(
    "/login",
    response_model=LoginResponse,
    description="Sets the HttpOnly access_token session cookie.",
)
def login(response: Response, user: User = Depends(authenticate_user)):
    set_session(response, create_access_token(user), EXPIRE_MINUTES * 60)
    return {"message": "Login successful", "must_change_password": user.must_change_password}


def set_session(response: Response, token: str, max_age: int):
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        max_age=max_age,
    )


class SessionChoice(BaseModel):
    is_companion: StrictBool


@router.post("/confirm-user", response_model=Message)
def confirm_user(
    choice: SessionChoice,
    response: Response,
    user: User = Depends(session_user),
    payload: dict = Depends(get_payload),
    db: Session = Depends(get_db),
):
    if user.role != UserRole.patient or user.must_change_password:
        raise HTTPException(403, "Patient login required")
    if user.is_companion is not None:
        raise HTTPException(409, "Already confirmed")
    # Consume the unconfirmed session exactly once, retaining its original expiry.
    remaining = payload["exp"] - int(datetime.now(UTC).timestamp())
    if remaining <= 0:
        raise HTTPException(401, "Session expired")
    token = create_access_token(user, is_companion=choice.is_companion, expires_at=payload["exp"])
    try:
        revoke_access_token(payload, db)
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Session changed") from None
    set_session(response, token, remaining)
    return {"message": "Session confirmed"}


@router.post("/logout", response_model=Message, dependencies=[Depends(revoke_access_token)])
def logout(response: Response):
    response.delete_cookie(
        key="access_token",
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
    )

    return {"message": "Logout successful"}


@router.get("/me", response_model=MeResponse)
def get_current_user(user: User = Depends(session_user), db: Session = Depends(get_db)):
    result = MeResponse(user=user)
    if user.cluster_id:
        facility = db.get(Cluster, user.cluster_id)
        result.user.facility_name = facility.name if facility else None
    if not user.must_change_password and user.role in (UserRole.patient, UserRole.caregiver):
        result.user.patient_ids = [p.id for p in accessible_patients(db, user)]
    return result
