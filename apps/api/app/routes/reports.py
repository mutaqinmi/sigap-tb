from typing import Annotated
from uuid import UUID

from core.databases.engine import get_db
from core.databases.models import ReportStatus, Specimen, TestReport, User, UserRole
from core.databases.schemas import (
    ReportApproval,
    ReportDraftCreate,
    ReportDraftUpdate,
    ReportRead,
    Version,
)
from core.services.auth import current_lab_technician, require_roles
from core.services.laboran import (
    create_report_draft,
    require_facility,
    scoped_report,
    transition,
)
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

router = APIRouter(prefix="/reports", tags=["reports"])
DB = Annotated[Session, Depends(get_db)]
Lab = Annotated[User, Depends(current_lab_technician)]
Staff = Annotated[
    User, Depends(require_roles(UserRole.lab_technician, UserRole.tb_programmer, UserRole.doctor))
]


@router.get("", response_model=list[ReportRead])
def reports(
    db: DB,
    user: Staff,
    status: ReportStatus | None = None,
    patient_id: UUID | None = None,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    stmt = (
        select(TestReport)
        .join(Specimen)
        .where(
            Specimen.examining_cluster_id == require_facility(user), Specimen.deleted_at.is_(None)
        )
    )
    if status:
        stmt = stmt.where(TestReport.status == status)
    if patient_id:
        stmt = stmt.where(TestReport.patient_id == patient_id)
    return db.scalars(
        stmt.order_by(TestReport.created_at.desc(), TestReport.id).limit(limit).offset(offset)
    ).all()


@router.post("/drafts", response_model=ReportRead, status_code=201)
def create_report_draft_route(payload: ReportDraftCreate, db: DB, user: Lab):
    return create_report_draft(db, payload.test_result_id, user)


@router.get("/{report_id}", response_model=ReportRead)
def get_report(report_id: UUID, db: DB, user: Staff):
    return scoped_report(db, report_id, user, False)


@router.put("/{report_id}", response_model=ReportRead)
def update_report_draft_route(report_id: UUID, payload: ReportDraftUpdate, db: DB, user: Lab):
    return transition(db, report_id, user, payload, "edit")


@router.post("/{report_id}/submit", response_model=ReportRead)
def submit(report_id: UUID, payload: Version, db: DB, user: Lab):
    return transition(db, report_id, user, payload, "submit")


@router.post("/{report_id}/approval", response_model=ReportRead)
def approve_report_route(
    report_id: UUID,
    payload: ReportApproval,
    db: DB,
    user: Annotated[User, Depends(require_roles(UserRole.doctor))],
):
    return transition(db, report_id, user, payload, "review")
