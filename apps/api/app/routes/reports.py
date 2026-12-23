from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.databases.engine import get_db
from core.databases.models import Specimen, TestReport, User, UserRole
from core.databases.schemas import ReportApproval, ReportDraftCreate
from core.services.auth import current_user, require_roles
from core.services.laboran import approve_report, create_report_draft, require_facility

router = APIRouter(
    prefix="/reports",
    tags=["reports"],
    dependencies=[Depends(current_user)],
)


@router.post("/drafts",dependencies=[Depends(require_roles(UserRole.lab_technician, UserRole.doctor))],)
def create_report_draft_route(payload: ReportDraftCreate,db: Session = Depends(get_db),user: User = Depends(require_roles(UserRole.lab_technician, UserRole.doctor)),) -> dict:
    report = create_report_draft(db,payload.specimen_id,payload.ai_draft,payload.final_content,user)
    return {
        "id": str(report.id),
        "specimen_id": str(report.specimen_id),
        "status": report.status.value,
        "ai_draft": report.ai_draft,
        "final_content": report.final_content,
    }


@router.get("/{report_id}",dependencies=[Depends(require_roles(UserRole.lab_technician, UserRole.doctor))],)
def get_report(report_id: UUID,db: Session = Depends(get_db),user: User = Depends(require_roles(UserRole.lab_technician, UserRole.doctor)),) -> dict:
    report = db.get(TestReport, report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")
    specimen = db.get(Specimen, report.specimen_id)
    if user.role == UserRole.lab_technician:
        if specimen is None or specimen.examining_cluster_id != require_facility(user):
            raise HTTPException(status_code=404, detail="Report not found")
    return {
        "id": str(report.id),
        "specimen_id": str(report.specimen_id),
        "status": report.status.value,
        "ai_draft": report.ai_draft,
        "final_content": report.final_content,
        "approved_by_id": str(report.approved_by_id) if report.approved_by_id else None,
        "approved_at": report.approved_at.isoformat() if report.approved_at else None,
    }


@router.post("/{report_id}/approval",dependencies=[Depends(require_roles(UserRole.lab_technician, UserRole.doctor))])
def approve_report_route(report_id: UUID,payload: ReportApproval,db: Session = Depends(get_db),user: User = Depends(require_roles(UserRole.lab_technician, UserRole.doctor)),) -> dict:
    report = approve_report(db, report_id, payload.final_content, user)
    return {
        "id": str(report.id),
        "specimen_id": str(report.specimen_id),
        "status": report.status.value,
        "final_content": report.final_content,
        "approved_at": report.approved_at.isoformat() if report.approved_at else None,
    }
