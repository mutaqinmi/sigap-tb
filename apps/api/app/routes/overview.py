from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal
from uuid import UUID

from core.databases.engine import get_db
from core.databases.models import (
    Cluster,
    Complaint,
    MedicationSchedule,
    Patient,
    PatientScreening,
    Specimen,
    SpecimenTestMethod,
    User,
    UserRole,
)
from core.databases.models.workflows import Appointment, ClinicSession, Notification
from core.services.auth import current_user, require_roles
from core.services.patient_access import accessible_patients, get_accessible_patient
from core.services.specimens import WIB
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from routes.visits import Visit, visit_read
from sqlalchemy import func, select
from sqlalchemy.orm import Session

router = APIRouter(tags=["overview"])
DB = Annotated[Session, Depends(get_db)]
Actor = Annotated[User, Depends(current_user)]


class Facility(BaseModel):
    id: UUID
    name: str
    type: str
    supported_methods: list[SpecimenTestMethod] | None = None


@router.get("/facilities", response_model=list[Facility])
def facilities(
    db: DB,
    user: Annotated[
        User,
        Depends(require_roles(UserRole.doctor, UserRole.tb_programmer, UserRole.lab_technician)),
    ],
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    return db.scalars(
        select(Cluster).order_by(Cluster.name, Cluster.id).limit(limit).offset(offset)
    ).all()


class Notice(BaseModel):
    id: UUID
    event: str
    subject_id: UUID
    created_at: datetime
    read_at: datetime | None


class Inbox(BaseModel):
    unread_count: int
    items: list[Notice]
    limit: int
    offset: int


@router.get("/notifications", response_model=Inbox)
def inbox(db: DB, user: Actor, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0)):
    mine = Notification.recipient_id == user.id
    unread = db.scalar(
        select(func.count()).select_from(Notification).where(mine, Notification.read_at.is_(None))
    )
    rows = db.scalars(
        select(Notification)
        .where(mine)
        .order_by(Notification.created_at.desc(), Notification.id)
        .limit(limit)
        .offset(offset)
    ).all()
    return dict(unread_count=unread, items=rows, limit=limit, offset=offset)


@router.patch("/notifications/{notification_id}", response_model=Notice)
def mark_read(notification_id: UUID, db: DB, user: Actor):
    row = db.scalar(
        select(Notification)
        .where(Notification.id == notification_id, Notification.recipient_id == user.id)
        .with_for_update()
    )
    if not row:
        raise HTTPException(404, "Notification not found")
    if not row.read_at:
        row.read_at = datetime.now(UTC)
        db.commit()
    return row


class AdminHome(BaseModel):
    role: Literal["admin"]
    active_users: int


class LabHome(BaseModel):
    role: Literal["laboran"]
    counts: dict[str, int]
    recent_receipts: list[UUID]


class StaffVisit(Visit):
    patient_code: str
    patient_name: str


class StaffHome(BaseModel):
    role: Literal["dokter", "programer"]
    patients: int
    pending_complaints: int
    upcoming_sessions: list[UUID]
    today_appointments: list[StaffVisit]


class Dose(BaseModel):
    schedule_id: UUID
    medication_name: str
    due_at: datetime


class PatientHome(BaseModel):
    role: Literal["pasien", "pendamping"]
    patient_id: UUID | None
    has_screening: bool = False
    appointments: list[Visit] = []
    doses: list[Dose] = []


@router.get("/dashboard")
def dashboard(
    db: DB, user: Actor, patient_id: UUID | None = None
) -> AdminHome | LabHome | StaffHome | PatientHome:
    now = datetime.now(WIB)
    role = user.role.value
    if user.role == UserRole.admin:
        return AdminHome(
            role=role,
            active_users=db.scalar(
                select(func.count(User.id)).where(User.is_active, User.deleted_at.is_(None))
            ),
        )
    if user.role == UserRole.lab_technician:
        scope = (Specimen.examining_cluster_id == user.cluster_id, Specimen.deleted_at.is_(None))
        counts = db.execute(
            select(Specimen.status, func.count()).where(*scope).group_by(Specimen.status)
        )
        recent = db.scalars(
            select(Specimen.id)
            .where(*scope, Specimen.lab_received_at.is_not(None))
            .order_by(Specimen.lab_received_at.desc())
            .limit(10)
        )
        return LabHome(
            role=role, counts={s.value: n for s, n in counts}, recent_receipts=list(recent)
        )
    if user.role in (UserRole.tb_programmer, UserRole.doctor):
        scope = (Patient.cluster_id == user.cluster_id, Patient.deleted_at.is_(None))
        patients = db.scalar(select(func.count(Patient.id)).where(*scope))
        complaints = db.scalar(
            select(func.count(Complaint.id))
            .join(Patient)
            .where(*scope, Complaint.triaged_at.is_(None))
        )
        sessions = db.scalars(
            select(ClinicSession.id)
            .where(
                ClinicSession.cluster_id == user.cluster_id,
                ClinicSession.status == "open",
                ClinicSession.ends_at > now,
            )
            .order_by(ClinicSession.starts_at)
            .limit(10)
        )
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        queue = db.execute(
            select(Appointment, ClinicSession, Patient)
            .select_from(Appointment)
            .join(ClinicSession, Appointment.session_id == ClinicSession.id)
            .join(Patient, Appointment.patient_id == Patient.id)
            .where(
                *scope,
                ClinicSession.cluster_id == user.cluster_id,
                ClinicSession.status == "open",
                Appointment.status != "cancelled",
                ClinicSession.starts_at >= start,
                ClinicSession.starts_at < start + timedelta(days=1),
            )
            .order_by(ClinicSession.starts_at, Appointment.created_at, Appointment.id)
        )
        return StaffHome(
            role=role,
            patients=patients,
            pending_complaints=complaints,
            upcoming_sessions=list(sessions),
            today_appointments=[
                StaffVisit(
                    **visit_read(a, s).model_dump(), patient_code=p.code, patient_name=p.name
                )
                for a, s, p in queue
            ],
        )
    if not patient_id:
        patients = accessible_patients(db, user)
        if len(patients) != 1:
            return PatientHome(role=role, patient_id=None)
        patient_id = patients[0].id
    get_accessible_patient(db, patient_id, user)
    visits = db.execute(
        select(Appointment, ClinicSession)
        .join(ClinicSession)
        .where(
            Appointment.patient_id == patient_id,
            Appointment.status == "scheduled",
            ClinicSession.ends_at >= now,
        )
        .order_by(ClinicSession.starts_at)
        .limit(10)
    )
    doses = db.scalars(
        select(MedicationSchedule)
        .where(
            MedicationSchedule.patient_id == patient_id,
            MedicationSchedule.is_active,
            (MedicationSchedule.start_date > now.date())
            | (
                (MedicationSchedule.start_date == now.date())
                & (MedicationSchedule.intake_time >= now.time())
            ),
        )
        .order_by(MedicationSchedule.start_date, MedicationSchedule.intake_time)
        .limit(30)
    )
    return PatientHome(
        role=role,
        patient_id=patient_id,
        has_screening=bool(
            db.scalar(select(PatientScreening.id).where(PatientScreening.patient_id == patient_id))
        ),
        appointments=[visit_read(a, s) for a, s in visits],
        doses=[
            Dose(
                schedule_id=r.id,
                medication_name=r.medication_name,
                due_at=datetime.combine(r.start_date, r.intake_time, WIB),
            )
            for r in doses
            if datetime.combine(r.start_date, r.intake_time, WIB) >= now
        ][:10],
    )
