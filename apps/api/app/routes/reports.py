from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from core.databases.engine import get_db
from core.databases.models import Specimen, TestReport, User, UserRole
from core.databases.schemas import (
    ReportApproval,
    ReportDraftCreate,
    ReportDraftUpdate,
)
from core.services.auth import current_user, require_roles
from core.services.laboran import (
    approve_report,
    create_report_draft,
    require_facility,
    update_report_draft,
)


def report_response(report: TestReport) -> dict:
    return {
        "id": str(report.id),
        "specimen_id": str(report.specimen_id),
        "source_test_result_id": (
            str(report.source_test_result_id)
            if report.source_test_result_id
            else None
        ),
        "patient_id": str(report.patient_id) if report.patient_id else None,
        "exam_date": report.exam_date.isoformat() if report.exam_date else None,
        "exam_time": report.exam_time.isoformat() if report.exam_time else None,
        "mycobacterium_tuberculosis_indication": (
            report.mycobacterium_tuberculosis_indication.value
            if report.mycobacterium_tuberculosis_indication
            else None
        ),
        "quantity": report.quantity.value if report.quantity else None,
        "rifampicin_resistance": (
            report.rifampicin_resistance.value
            if report.rifampicin_resistance
            else None
        ),
        "method": report.method.value if report.method else None,
        "result": report.result.value if report.result else None,
        "value": report.value,
        "notes": report.notes,
        "entered_by_id": (
            str(report.entered_by_id) if report.entered_by_id else None
        ),
        "tested_at": report.tested_at.isoformat() if report.tested_at else None,
        "status": report.status.value,
        "ai_draft": report.ai_draft,
        "final_content": report.final_content,
        "approved_by_id": (
            str(report.approved_by_id) if report.approved_by_id else None
        ),
        "approved_at": report.approved_at.isoformat() if report.approved_at else None,
    }


router = APIRouter(
    prefix="/reports",
    tags=["reports"],
    dependencies=[Depends(current_user)],
)


@router.post(
    "/drafts",
    dependencies=[Depends(require_roles(UserRole.lab_technician, UserRole.doctor))],
)
def create_report_draft_route(
    payload: ReportDraftCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.lab_technician, UserRole.doctor)),
) -> dict:
    report = create_report_draft(db, payload.test_result_id, user)
    return report_response(report)


@router.put(
    "/{report_id}",
    dependencies=[Depends(require_roles(UserRole.lab_technician, UserRole.doctor))],
)
def update_report_draft_route(
    report_id: UUID,
    payload: ReportDraftUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.lab_technician, UserRole.doctor)),
) -> dict:
    report = update_report_draft(db, report_id, payload.ai_draft, user)
    return report_response(report)


@router.get("/{report_id}",dependencies=[Depends(require_roles(UserRole.lab_technician, UserRole.doctor))],)
def get_report(report_id: UUID,db: Session = Depends(get_db),user: User = Depends(require_roles(UserRole.lab_technician, UserRole.doctor)),) -> dict:
    report = db.get(TestReport, report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")
    specimen = db.get(Specimen, report.specimen_id)
    if user.role == UserRole.lab_technician:
        if specimen is None or specimen.examining_cluster_id != require_facility(user):
            raise HTTPException(status_code=404, detail="Report not found")
    return report_response(report)


@router.post("/{report_id}/approval",dependencies=[Depends(require_roles(UserRole.lab_technician, UserRole.doctor))])
def approve_report_route(report_id: UUID,payload: ReportApproval,db: Session = Depends(get_db),user: User = Depends(require_roles(UserRole.lab_technician, UserRole.doctor)),) -> dict:
    report = approve_report(db, report_id, payload.final_content, user)
    return report_response(report)
