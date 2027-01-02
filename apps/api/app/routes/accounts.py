from secrets import token_urlsafe
from typing import Annotated, Literal
from uuid import UUID

from core.databases.engine import get_db
from core.databases.models import Cluster, Patient, User, UserRole
from core.databases.schemas import UserResponse
from core.services.auth import hasher, require_roles, session_user, throttle
from core.services.events import audit
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

router = APIRouter(tags=["accounts"])
Programer = Annotated[User, Depends(require_roles(UserRole.tb_programmer))]
DB = Annotated[Session, Depends(get_db)]


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=256)
    new_password: str = Field(min_length=12, max_length=256)


class PasswordResetResponse(BaseModel):
    temporary_password: str
    user_id: UUID


class UserCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    role: Literal[UserRole.patient, UserRole.lab_technician]
    username: str = Field(min_length=1, max_length=50)
    full_name: str = Field(min_length=1, max_length=150)
    cluster_id: UUID
    email: EmailStr | None = Field(None, max_length=150)
    phone_number: str | None = Field(None, pattern=r"^\+?[0-9]{7,15}$")
    patient_id: UUID | None = None


class UserDetail(UserResponse):
    is_active: bool


@router.patch("/auth/password", status_code=204)
def change_password(payload: PasswordChange, db: DB, user: Annotated[User, Depends(session_user)]):
    if (
        user.role == UserRole.patient
        and not user.must_change_password
        and user.is_companion is not False
    ):
        raise HTTPException(403, "Patient confirmation required")
    throttle(f"password:{user.id}")
    db.refresh(user, with_for_update=True)
    if not hasher.verify(payload.current_password, user.hashed_password):
        raise HTTPException(403, "Incorrect password")
    if payload.current_password == payload.new_password:
        raise HTTPException(422, "Choose a different password")
    user.hashed_password = hasher.hash(payload.new_password)
    user.must_change_password = False
    user.session_version += 1
    audit(db, user, user, "password_changed")
    db.commit()


def managed_users(programer: User):
    """A legacy patient account may have a facility only on its patient record."""
    if programer.cluster_id is None:
        raise HTTPException(403, "Facility required")
    linked = select(Patient.id).where(Patient.user_id == User.id)
    local = linked.where(Patient.cluster_id == programer.cluster_id, Patient.deleted_at.is_(None))
    same = User.cluster_id == programer.cluster_id
    return select(User).where(
        User.deleted_at.is_(None),
        ((User.role == UserRole.lab_technician) & same)
        | (
            (User.role == UserRole.patient)
            & ((same & ~linked.exists()) | ((same | User.cluster_id.is_(None)) & local.exists()))
        ),
    )


@router.get("/users", response_model=list[UserDetail])
def users(
    db: DB,
    programer: Programer,
    role: UserRole | None = None,
    cluster_id: UUID | None = None,
    search: str = "",
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    stmt = managed_users(programer)
    if role:
        stmt = stmt.where(User.role == role)
    if cluster_id:
        stmt = stmt.where(User.cluster_id == cluster_id)
    if search:
        stmt = stmt.where(
            User.username.icontains(search, autoescape=True)
            | User.full_name.icontains(search, autoescape=True)
        )
    return db.scalars(stmt.order_by(User.username).limit(limit).offset(offset)).all()


@router.get("/users/{user_id}", response_model=UserDetail)
def account(user_id: UUID, db: DB, programer: Programer):
    user = db.scalar(managed_users(programer).where(User.id == user_id))
    if not user:
        raise HTTPException(404, "User not found")
    return user


def issue_password(db, user, programer, response, patient=None):
    throttle(f"issue:{programer.id}")
    password = token_urlsafe(18)
    user.hashed_password = hasher.hash(password)
    user.must_change_password = True
    db.flush()
    if patient:
        patient.user_id = user.id
    user.session_version += 1
    audit(db, programer, user, "temporary_password_issued")
    db.commit()
    response.headers["Cache-Control"] = "no-store"
    return PasswordResetResponse(temporary_password=password, user_id=user.id)


@router.post("/users", status_code=201)
def create_account(
    payload: UserCreate, db: DB, programer: Programer, response: Response
) -> PasswordResetResponse:
    if payload.cluster_id != programer.cluster_id:
        raise HTTPException(403, "Outside facility")
    if (payload.role == UserRole.patient) != bool(payload.patient_id):
        raise HTTPException(422, "Only patient accounts require a patient record")
    if not db.get(Cluster, payload.cluster_id):
        raise HTTPException(404, "Facility not found")
    user = User(
        **payload.model_dump(exclude={"patient_id"}),
        is_caregiver=False,
    )
    patient = None
    if payload.patient_id:
        patient = db.get(Patient, payload.patient_id, with_for_update=True)
        if not patient or patient.deleted_at or patient.cluster_id != payload.cluster_id:
            raise HTTPException(404, "Patient not found")
        if patient.user_id:
            raise HTTPException(409, "Already linked")

    db.add(user)
    return issue_password(db, user, programer, response, patient)


@router.post("/users/{user_id}/reset-password")
def reset_password(
    user_id: UUID, db: DB, programer: Programer, response: Response
) -> PasswordResetResponse:
    user = db.scalar(managed_users(programer).where(User.id == user_id).with_for_update())
    if not user:
        raise HTTPException(404, "User not found")
    return issue_password(db, user, programer, response)
