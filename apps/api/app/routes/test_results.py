from datetime import date, datetime
from io import BytesIO
from typing import Annotated
from uuid import UUID

from core.databases.engine import get_db
from core.databases.models import (
    ReportStatus,
    Specimen,
    TestReport,
    TestResult,
    User,
    UserRole,
)
from core.databases.models.workflows import Attachment
from core.databases.schemas import TestResultCreate, TestResultRead, Version
from core.services.auth import current_lab_technician, require_roles
from core.services.events import audit
from core.services.laboran import enter_test_result, require_facility, validate_result
from fastapi import APIRouter, Depends, HTTPException, Query, Response, UploadFile
from pydantic import BaseModel
from pypdf import PdfReader
from sqlalchemy import select
from sqlalchemy.orm import Session

router = APIRouter(prefix="/test-results", tags=["test-results"])
DB = Annotated[Session, Depends(get_db)]
Lab = Annotated[User, Depends(current_lab_technician)]
Staff = Annotated[
    User, Depends(require_roles(UserRole.lab_technician, UserRole.tb_programmer, UserRole.doctor))
]


def scoped(user):
    return (
        select(TestResult)
        .join(Specimen)
        .where(
            Specimen.examining_cluster_id == require_facility(user), Specimen.deleted_at.is_(None)
        )
    )


def result_for(db, user, result_id, write=False):
    stmt = scoped(user).where(TestResult.id == result_id)
    row = db.scalar(stmt.with_for_update(of=TestResult) if write else stmt)
    if not row:
        raise HTTPException(404, "Result not found")
    if write and db.scalar(
        select(TestReport.id).where(
            TestReport.source_test_result_id == row.id,
            TestReport.status.in_([ReportStatus.final, ReportStatus.submitted]),
        )
    ):
        raise HTTPException(409, "Result locked")
    return row


@router.post("", response_model=TestResultRead, status_code=201)
def enter_test_result_route(payload: TestResultCreate, db: DB, user: Lab):
    return enter_test_result(db, payload, user)


@router.get("", response_model=list[TestResultRead])
def list_test_results(
    db: DB,
    user: Staff,
    patient_id: UUID | None = None,
    specimen_id: UUID | None = None,
    exam_date: date | None = None,
    report_status: ReportStatus | None = None,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    stmt = scoped(user)
    if patient_id:
        stmt = stmt.where(TestResult.patient_id == patient_id)
    if specimen_id:
        stmt = stmt.where(TestResult.specimen_id == specimen_id)
    if exam_date:
        stmt = stmt.where(TestResult.exam_date == exam_date)
    if report_status:
        stmt = stmt.join(TestReport, TestReport.source_test_result_id == TestResult.id).where(
            TestReport.status == report_status
        )
    return db.scalars(
        stmt.order_by(TestResult.tested_at.desc(), TestResult.id).limit(limit).offset(offset)
    ).all()


@router.get("/{result_id}", response_model=TestResultRead)
def get_test_result(result_id: UUID, db: DB, user: Staff):
    return result_for(db, user, result_id)


class Correction(Version):
    result: TestResultCreate


@router.patch("/{result_id}", response_model=TestResultRead)
def correct(result_id: UUID, payload: Correction, db: DB, user: Lab):
    row = result_for(db, user, result_id, True)
    data = payload.result
    if (
        row.version != payload.expected_version
        or row.specimen_id != data.specimen_id
        or row.previous_attempt_id != data.previous_attempt_id
        or row.technical_outcome != data.technical_outcome
    ):
        raise HTTPException(409, "Stale or incompatible attempt")
    validate_result(db, db.get(Specimen, row.specimen_id), data)
    report = db.scalar(
        select(TestReport).where(TestReport.source_test_result_id == row.id).with_for_update()
    )
    if report and report.status in (ReportStatus.submitted, ReportStatus.final):
        raise HTTPException(409, "Result locked")
    audit(
        db,
        user,
        row,
        "result_corrected",
        previous=TestResultRead.model_validate(row).model_dump(mode="json"),
    )
    row.version += 1
    for k, v in data.model_dump().items():
        setattr(row, k, v)
        if report and hasattr(TestReport, k):
            setattr(report, k, v)
    if report:
        report.source_version = row.version
        report.version += 1
        report.status = ReportStatus.returned
        report.returned_reason = "Result changed. Revise draft."
    db.commit()
    return row


class AttachmentRead(BaseModel):
    id: UUID
    result_id: UUID
    size: int
    created_at: datetime


@router.get("/{result_id}/attachments", response_model=list[AttachmentRead])
def attachments(result_id: UUID, db: DB, user: Staff):
    result_for(db, user, result_id)
    return db.scalars(
        select(Attachment).where(Attachment.result_id == result_id).order_by(Attachment.created_at)
    ).all()


@router.post(
    "/{result_id}/attachments",
    response_model=AttachmentRead,
    status_code=201,
    responses={413: {"description": "PDF exceeds 10 MiB"}},
)
def upload(result_id: UUID, file: UploadFile, db: DB, user: Lab):
    result_for(db, user, result_id, True)
    limit = 10 * 1024 * 1024
    data = file.file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, "PDF exceeds 10 MiB")
    if (
        file.content_type != "application/pdf"
        or not data.startswith(b"%PDF-")
        or not data.rstrip().endswith(b"%%EOF")
    ):
        raise HTTPException(422, "Invalid PDF")
    try:
        pdf = PdfReader(BytesIO(data), strict=True)
        if pdf.is_encrypted or not len(pdf.pages):
            raise ValueError()
    except Exception:
        raise HTTPException(422, "Unreadable PDF") from None
    row = Attachment(result_id=result_id, uploaded_by_id=user.id, content=data, size=len(data))
    db.add(row)
    db.commit()
    return row


@router.get(
    "/{result_id}/attachments/{attachment_id}",
    response_class=Response,
    responses={
        200: {"content": {"application/pdf": {"schema": {"type": "string", "format": "binary"}}}}
    },
)
def download(result_id: UUID, attachment_id: UUID, db: DB, user: Staff):
    result_for(db, user, result_id)
    row = db.get(Attachment, attachment_id)
    if not row or row.result_id != result_id:
        raise HTTPException(404, "Attachment not found")
    return Response(
        row.content,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{row.id}.pdf"',
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )
