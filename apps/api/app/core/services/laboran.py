from datetime import date, datetime, timezone
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from core.databases.models import (
    AuditLog,
    DailyPlanStatus,
    DailySamplePlan,
    GuidelineChunk,
    GuidelineDocument,
    LabDailyQuota,
    ReportStatus,
    RecollectionStatus,
    SampleBatch,
    SampleBatchItem,
    SampleBatchStatus,
    Specimen,
    SpecimenRecollectionRequest,
    SpecimenStatus,
    TestReport,
    TestResult,
    User,
)


def require_facility(user: User) -> UUID:
    if user.cluster_id is None:
        raise HTTPException(status_code=403, detail="Laboran facility is not configured")
    return user.cluster_id


def scan_specimen(db: Session, qr_code: str, user: User) -> Specimen:
    cluster_id = require_facility(user)
    specimen = db.scalars(
        select(Specimen).where(
            Specimen.qr_code == qr_code,
            Specimen.deleted_at.is_(None),
        )
    ).first()
    if specimen is None:
        raise HTTPException(status_code=404, detail="Specimen not found")
    if specimen.examining_cluster_id != cluster_id:
        raise HTTPException(status_code=404, detail="Specimen not found")

    old_status = specimen.status.value
    specimen.status = SpecimenStatus.received
    specimen.lab_received_at = datetime.now(timezone.utc)
    specimen.received_by_id = user.id
    db.add(
        AuditLog(
            user_id=user.id,
            action="specimen_scanned",
            table_name="specimens",
            record_id=str(specimen.id),
            old_data={"status": old_status},
            new_data={"status": specimen.status.value},
        )
    )
    db.commit()
    db.refresh(specimen)
    return specimen


def request_recollection(
    db: Session,
    specimen_id: UUID,
    reason: str,
    user: User,
) -> SpecimenRecollectionRequest:
    cluster_id = require_facility(user)
    specimen = db.get(Specimen, specimen_id)
    if specimen is None or specimen.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Specimen not found")
    if specimen.examining_cluster_id != cluster_id:
        raise HTTPException(status_code=404, detail="Specimen not found")

    request = SpecimenRecollectionRequest(
        specimen_id=specimen.id,
        requested_by_id=user.id,
        reason=reason.strip(),
        status=RecollectionStatus.requested,
    )
    if not request.reason:
        raise HTTPException(status_code=422, detail="Recollection reason is required")
    specimen.status = SpecimenStatus.ineligible
    db.add(request)
    db.commit()
    db.refresh(request)
    return request


def get_or_create_quota(
    db: Session,
    cluster_id: UUID,
    quota_date: date,
    daily_limit: int = 30,
) -> LabDailyQuota:
    quota = db.scalars(
        select(LabDailyQuota).where(
            LabDailyQuota.cluster_id == cluster_id,
            LabDailyQuota.quota_date == quota_date,
        )
    ).first()
    if quota is None:
        quota = LabDailyQuota(
            cluster_id=cluster_id,
            quota_date=quota_date,
            daily_limit=daily_limit,
            used_count=0,
        )
        db.add(quota)
        db.commit()
        db.refresh(quota)
    return quota


def generate_daily_plan(
    db: Session,
    quota_date: date,
    user: User,
) -> DailySamplePlan:
    cluster_id = require_facility(user)
    quota = get_or_create_quota(db, cluster_id, quota_date)

    specimens = list(
        db.scalars(
            select(Specimen)
            .where(
                Specimen.examining_cluster_id == cluster_id,
                Specimen.deleted_at.is_(None),
                Specimen.status.in_(
                    [SpecimenStatus.received, SpecimenStatus.eligible]
                ),
            )
            .order_by(
                Specimen.storage_deadline_at.asc().nulls_last(),
                Specimen.collected_at.asc(),
            )
            .limit(quota.daily_limit)
        )
    )
    plan = db.scalars(
        select(DailySamplePlan).where(
            DailySamplePlan.cluster_id == cluster_id,
            DailySamplePlan.plan_date == quota_date,
        )
    ).first()
    if plan is None:
        plan = DailySamplePlan(
            cluster_id=cluster_id,
            plan_date=quota_date,
            status=DailyPlanStatus.draft,
            generated_by_id=user.id,
        )
        db.add(plan)

    plan.priority_specimen_ids = [str(specimen.id) for specimen in specimens]
    plan.rationale = (
        "Prioritas diurutkan berdasarkan batas simpan terdekat, "
        f"dengan kuota harian {quota.daily_limit} pemeriksaan."
    )
    db.commit()
    db.refresh(plan)
    return plan


def propose_batch(
    db: Session,
    specimen_ids: list[UUID],
    notes: str | None,
    user: User,
) -> SampleBatch:
    cluster_id = require_facility(user)
    if not specimen_ids:
        raise HTTPException(status_code=422, detail="At least one specimen is required")

    batch = SampleBatch(
        cluster_id=cluster_id,
        proposed_by_id=user.id,
        status=SampleBatchStatus.proposed,
        notes=notes,
    )
    db.add(batch)
    db.flush()

    for position, specimen_id in enumerate(specimen_ids, 1):
        specimen = db.get(Specimen, specimen_id)
        if (
            specimen is None
            or specimen.deleted_at is not None
            or specimen.examining_cluster_id != cluster_id
        ):
            raise HTTPException(status_code=404, detail=f"Specimen {specimen_id} not found")
        db.add(
            SampleBatchItem(
                batch_id=batch.id,
                specimen_id=specimen.id,
                position=position,
            )
        )
    db.commit()
    db.refresh(batch)
    return batch


def approve_batch(
    db: Session,
    batch_id: UUID,
    approved: bool,
    notes: str | None,
    user: User,
) -> SampleBatch:
    cluster_id = require_facility(user)
    batch = db.get(SampleBatch, batch_id)
    if batch is None or batch.cluster_id != cluster_id:
        raise HTTPException(status_code=404, detail="Sample batch not found")
    if batch.status != SampleBatchStatus.proposed:
        raise HTTPException(status_code=409, detail="Batch is no longer pending")

    now = datetime.now(timezone.utc)
    if approved:
        batch.status = SampleBatchStatus.approved
        batch.approved_by_id = user.id
        batch.approved_at = now
    else:
        batch.status = SampleBatchStatus.cancelled
    batch.notes = notes or batch.notes
    db.commit()
    db.refresh(batch)
    return batch


def dispatch_batch(db: Session, batch_id: UUID, user: User) -> SampleBatch:
    cluster_id = require_facility(user)
    batch = db.get(SampleBatch, batch_id)
    if batch is None or batch.cluster_id != cluster_id:
        raise HTTPException(status_code=404, detail="Sample batch not found")
    if batch.status != SampleBatchStatus.approved:
        raise HTTPException(status_code=409, detail="Batch must be approved before dispatch")

    batch.status = SampleBatchStatus.dispatched
    batch.dispatched_at = datetime.now(timezone.utc)
    items = db.scalars(
        select(SampleBatchItem).where(SampleBatchItem.batch_id == batch.id)
    ).all()
    for item in items:
        specimen = db.get(Specimen, item.specimen_id)
        if specimen is not None:
            specimen.status = SpecimenStatus.in_transit

    db.commit()
    db.refresh(batch)
    return batch


def enter_test_result(
    db: Session,
    result_data,
    user: User,
) -> TestResult:
    cluster_id = require_facility(user)
    specimen = db.get(Specimen, result_data.specimen_id)
    if (
        specimen is None
        or specimen.deleted_at is not None
        or specimen.examining_cluster_id != cluster_id
    ):
        raise HTTPException(status_code=404, detail="Specimen not found")
    if specimen.status not in {SpecimenStatus.eligible, SpecimenStatus.in_transit, SpecimenStatus.received}:
        raise HTTPException(status_code=409, detail="Specimen is not eligible for testing")

    result = TestResult(
        specimen_id=specimen.id,
        patient_id=specimen.patient_id,
        exam_date=result_data.exam_date,
        exam_time=result_data.exam_time,
        method=result_data.method,
        mycobacterium_tuberculosis_indication=result_data.mycobacterium_tuberculosis_indication,
        quantity=result_data.quantity,
        rifampicin_resistance=result_data.rifampicin_resistance,
        result=result_data.result,
        value=result_data.value,
        notes=result_data.notes,
        entered_by_id=user.id,
    )
    specimen.status = SpecimenStatus.tested
    db.add(result)
    db.commit()
    db.refresh(result)
    return result


def create_report_draft(
    db: Session,
    test_result_id: UUID,
    user: User,
) -> TestReport:
    result = db.get(TestResult, test_result_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Test result not found")
    specimen = db.get(Specimen, result.specimen_id)
    cluster_id = require_facility(user)
    if (
        specimen is None
        or specimen.deleted_at is not None
        or specimen.examining_cluster_id != cluster_id
    ):
        raise HTTPException(status_code=404, detail="Test result not found")

    report = db.scalars(
        select(TestReport).where(TestReport.specimen_id == specimen.id)
    ).first()
    if report is not None:
        raise HTTPException(
            status_code=409,
            detail="A report already exists for this specimen",
        )

    report = TestReport(
        specimen_id=specimen.id,
        source_test_result_id=result.id,
        patient_id=result.patient_id,
        exam_date=result.exam_date,
        exam_time=result.exam_time,
        mycobacterium_tuberculosis_indication=(
            result.mycobacterium_tuberculosis_indication
        ),
        quantity=result.quantity,
        rifampicin_resistance=result.rifampicin_resistance,
        method=result.method,
        result=result.result,
        value=result.value,
        notes=result.notes,
        entered_by_id=result.entered_by_id,
        tested_at=result.tested_at,
        status=ReportStatus.draft,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


def update_report_draft(
    db: Session,
    report_id: UUID,
    ai_draft: str,
    user: User,
) -> TestReport:
    report = db.get(TestReport, report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")
    if report.status == ReportStatus.final:
        raise HTTPException(
            status_code=409,
            detail="A finalized report cannot be edited as a draft",
        )
    specimen = db.get(Specimen, report.specimen_id)
    if (
        specimen is None
        or specimen.deleted_at is not None
        or specimen.examining_cluster_id != require_facility(user)
    ):
        raise HTTPException(status_code=404, detail="Report not found")
    if not ai_draft.strip():
        raise HTTPException(status_code=422, detail="Draft content is required")

    report.ai_draft = ai_draft.strip()
    report.status = ReportStatus.edited
    report.edited_by_id = user.id
    db.commit()
    db.refresh(report)
    return report


def approve_report(
    db: Session,
    report_id: UUID,
    final_content: str,
    user: User,
) -> TestReport:
    report = db.get(TestReport, report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")
    specimen = db.get(Specimen, report.specimen_id)
    cluster_id = require_facility(user)
    if specimen is None or specimen.examining_cluster_id != cluster_id:
        raise HTTPException(status_code=404, detail="Report not found")
    if not final_content.strip():
        raise HTTPException(status_code=422, detail="Final report content is required")

    report.status = ReportStatus.final
    report.final_content = final_content.strip()
    report.approved_by_id = user.id
    report.approved_at = datetime.now(timezone.utc)
    report.edited_by_id = user.id
    specimen.status = SpecimenStatus.completed
    db.commit()
    db.refresh(report)
    return report


def query_guidelines(db: Session, question: str) -> dict:
    terms = [term for term in question.lower().split() if len(term) >= 3]
    query = select(GuidelineChunk).join(GuidelineDocument).where(
        GuidelineDocument.is_active.is_(True)
    )
    if terms:
        query = query.where(
            or_(
                *[
                    GuidelineChunk.content.ilike(f"%{term}%")
                    for term in terms[:8]
                ]
            )
        )
    chunks = list(db.scalars(query.limit(5)))
    if not chunks:
        return {
            "answer": "Informasi tidak ditemukan dalam pedoman yang tersimpan.",
            "citations": [],
            "sources": [],
        }

    citations = []
    sources = []
    for chunk in chunks:
        document = db.get(GuidelineDocument, chunk.document_id)
        citations.append(chunk.citation)
        if document is not None:
            sources.append({
                "title": document.title,
                "source_code": document.source_code,
                "version": document.version,
                "source_url": document.source_url,
            })
    return {
        "answer": "Informasi yang relevan ditemukan pada pedoman berikut.",
        "citations": citations,
        "sources": sources,
        "chunks": [
            {
                "section_title": chunk.section_title,
                "citation": chunk.citation,
                "content": chunk.content,
            }
            for chunk in chunks
        ],
    }
