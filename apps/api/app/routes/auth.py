from core.databases.engine import get_db
from core.databases.models import Cluster, UserRole
from core.databases.models.identity import User
from core.databases.schemas import MeResponse
from core.services.auth import (
    COOKIE_SECURE,
    EXPIRE_MINUTES,
    authenticate_user,
    create_access_token,
    revoke_access_token,
    session_user,
)
from core.services.patient_access import accessible_patients
from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel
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
    token = create_access_token(user)

    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        max_age=EXPIRE_MINUTES * 60,
    )

    return {"message": "Login successful", "must_change_password": user.must_change_password}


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
