from datetime import date, datetime, time, timezone
from uuid import UUID

from core.agent.retriever import search_guidelines
from core.databases.models import (
    Cluster,
    DailyPlanStatus,
    DailySamplePlan,
    LabDailyQuota,
    RecollectionStatus,
    ReportStatus,
    SampleBatch,
    SampleBatchItem,
    SampleBatchStatus,
    Specimen,
    SpecimenRecollectionRequest,
    SpecimenStatus,
    SpecimenTestMethod,
    TestMethod,
    TestReport,
    TestResult,
    TestResultStatus,
    User,
    UserRole,
)
from core.services.events import audit
from core.services.specimens import WIB
from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session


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

    return specimen


def request_recollection(
    db: Session,
    specimen_id: UUID,
    reason: str,
    user: User,
) -> SpecimenRecollectionRequest:
    cluster_id = require_facility(user)
    specimen = db.get(Specimen, specimen_id, with_for_update=True)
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
    if specimen.status != SpecimenStatus.ineligible:
        raise HTTPException(409, "Rejection required")
    audit(db, user, specimen, "recollection_requested")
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
    db.get(Cluster, cluster_id, with_for_update=True)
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
        db.flush()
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
                Specimen.status.in_([SpecimenStatus.received, SpecimenStatus.eligible]),
            )
            .order_by(
                Specimen.storage_deadline_at.asc().nulls_last(),
                Specimen.collected_at.asc(),
            )
            .where(
                Specimen.storage_deadline_at
                > max(datetime.now(WIB), datetime.combine(quota_date, time.min, WIB))
            )
            .limit(max(0, quota.daily_limit - quota.used_count))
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

    if plan.status == DailyPlanStatus.finalized:
        raise HTTPException(409, "Plan finalized")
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
    if not specimen_ids or len(set(specimen_ids)) != len(specimen_ids):
        raise HTTPException(status_code=422, detail="At least one specimen is required")

    batch = SampleBatch(
        cluster_id=cluster_id,
        proposed_by_id=user.id,
        status=SampleBatchStatus.proposed,
        notes=notes,
    )
    db.add(batch)
    db.flush()

    db.scalars(
        select(Specimen)
        .where(Specimen.id.in_(specimen_ids))
        .order_by(Specimen.id)
        .with_for_update()
    ).all()
    destination = None
    for position, specimen_id in enumerate(specimen_ids, 1):
        specimen = db.get(Specimen, specimen_id, with_for_update=True)
        if (
            specimen is None
            or specimen.deleted_at is not None
            or specimen.origin_cluster_id != cluster_id
        ):
            raise HTTPException(status_code=404, detail=f"Specimen {specimen_id} not found")
        if (
            specimen.status != SpecimenStatus.collected
            or not specimen.storage_deadline_at
            or specimen.storage_deadline_at <= datetime.now(timezone.utc)
            or db.scalar(
                select(SampleBatchItem.id)
                .join(SampleBatch)
                .where(
                    SampleBatchItem.specimen_id == specimen_id,
                    SampleBatch.status != SampleBatchStatus.cancelled,
                )
            )
        ):
            raise HTTPException(409, "Specimen unavailable")
        if not specimen.examining_cluster_id or (
            destination and destination != specimen.examining_cluster_id
        ):
            raise HTTPException(409, "Batch must have one receiving facility")
        destination = specimen.examining_cluster_id
        if batch.expires_at is None or specimen.storage_deadline_at < batch.expires_at:
            batch.expires_at = specimen.storage_deadline_at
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
    batch = db.get(SampleBatch, batch_id, with_for_update=True)
    if batch is None or batch.cluster_id != cluster_id:
        raise HTTPException(status_code=404, detail="Sample batch not found")
    if batch.status != SampleBatchStatus.proposed:
        raise HTTPException(status_code=409, detail="Batch is no longer pending")

    now = datetime.now(timezone.utc)
    if approved:
        batch_members(db, batch)
        batch.status = SampleBatchStatus.approved
        batch.approved_by_id = user.id
        batch.approved_at = now
    else:
        batch.status = SampleBatchStatus.cancelled
    batch.version += 1
    audit(db, user, batch, "batch_reviewed", approved=approved)
    batch.notes = notes or batch.notes
    db.commit()
    db.refresh(batch)
    return batch


def batch_members(db, batch):
    members = db.scalars(
        select(Specimen)
        .join(SampleBatchItem)
        .where(SampleBatchItem.batch_id == batch.id)
        .order_by(Specimen.id)
        .with_for_update()
    ).all()
    if not members or any(
        s.deleted_at
        or s.origin_cluster_id != batch.cluster_id
        or not s.examining_cluster_id
        or s.examining_cluster_id != members[0].examining_cluster_id
        or s.status != SpecimenStatus.collected
        or not s.storage_deadline_at
        or s.storage_deadline_at <= datetime.now(timezone.utc)
        for s in members
    ):
        raise HTTPException(409, "Batch no longer available")
    return members


def dispatch_batch(db: Session, batch_id: UUID, user: User) -> SampleBatch:
    cluster_id = require_facility(user)
    batch = db.get(SampleBatch, batch_id, with_for_update=True)
    if batch is None or batch.cluster_id != cluster_id:
        raise HTTPException(status_code=404, detail="Sample batch not found")
    if batch.status == SampleBatchStatus.dispatched:
        return batch
    if batch.status != SampleBatchStatus.approved:
        raise HTTPException(status_code=409, detail="Batch must be approved before dispatch")

    batch.status = SampleBatchStatus.dispatched
    batch.version += 1
    audit(db, user, batch, "batch_dispatched")
    batch.dispatched_at = datetime.now(timezone.utc)
    for specimen in batch_members(db, batch):
        specimen.status = SpecimenStatus.in_transit
        audit(
            db, user, specimen, "dispatched", batch_id=str(batch.id), status=specimen.status.value
        )
    db.commit()
    db.refresh(batch)
    return batch


def validate_result(db, specimen, data):
    methods = {
        SpecimenTestMethod.tcm: TestMethod.tcm,
        SpecimenTestMethod.mikroskopis: TestMethod.bta,
    }
    if methods.get(specimen.test_method) != data.method:
        raise HTTPException(422, "Method mismatch")
    if data.reviewer_id:
        reviewer = db.get(User, data.reviewer_id)
        if (
            not reviewer
            or reviewer.role != UserRole.tb_programmer
            or reviewer.cluster_id != (specimen.origin_cluster_id or specimen.examining_cluster_id)
            or not reviewer.is_active
            or reviewer.deleted_at
        ):
            raise HTTPException(422, "Invalid reviewer")


def enter_test_result(
    db: Session,
    result_data,
    user: User,
) -> TestResult:
    cluster_id = require_facility(user)
    specimen = db.get(Specimen, result_data.specimen_id, with_for_update=True)
    if (
        specimen is None
        or specimen.deleted_at is not None
        or specimen.examining_cluster_id != cluster_id
    ):
        raise HTTPException(status_code=404, detail="Specimen not found")
    if specimen.status != SpecimenStatus.tested:
        raise HTTPException(409, "Start testing first")
    validate_result(db, specimen, result_data)
    previous = db.scalar(
        select(TestResult)
        .where(TestResult.specimen_id == specimen.id)
        .order_by(TestResult.tested_at.desc(), TestResult.id)
    )
    if result_data.previous_attempt_id != (previous.id if previous else None) or (
        previous and previous.result != TestResultStatus.invalid
    ):
        raise HTTPException(409, "Invalid attempt reference")
    result = TestResult(
        tested_at=datetime.now(timezone.utc),
        **result_data.model_dump(),
        patient_id=specimen.patient_id,
        entered_by_id=user.id,
    )
    if result.result != TestResultStatus.invalid:
        specimen.status = SpecimenStatus.completed
    audit(db, user, specimen, "result_recorded", status=specimen.status.value)
    db.add(result)
    db.commit()
    db.refresh(result)
    return result


def create_report_draft(
    db: Session,
    test_result_id: UUID,
    user: User,
) -> TestReport:
    result = db.get(TestResult, test_result_id, with_for_update=True)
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

    report = db.scalars(select(TestReport).where(TestReport.specimen_id == specimen.id)).first()
    if report is not None:
        raise HTTPException(
            status_code=409,
            detail="A report already exists for this specimen",
        )

    if result.result == TestResultStatus.invalid:
        raise HTTPException(409, "Valid attempt required")
    from core.agent.lab_report import draft_report
    from core.databases.models.workflows import Attachment

    pdf = None
    if result.method == TestMethod.tcm:
        pdf = db.scalar(
            select(Attachment.content)
            .where(Attachment.result_id == result.id)
            .order_by(Attachment.created_at.desc(), Attachment.id)
            .limit(1)
        )

    report = TestReport(
        specimen_id=specimen.id,
        source_test_result_id=result.id,
        source_version=result.version,
        ai_draft=draft_report(result, pdf),
        patient_id=result.patient_id,
        exam_date=result.exam_date,
        exam_time=result.exam_time,
        mycobacterium_tuberculosis_indication=(result.mycobacterium_tuberculosis_indication),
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


def visible_reports(user):
    facility = require_facility(user)
    stmt = select(TestReport).join(Specimen).where(Specimen.deleted_at.is_(None))
    if user.role != UserRole.tb_programmer:
        return stmt.where(Specimen.examining_cluster_id == facility)
    # Older doctor assignments belong to the facility queue after the role change.
    legacy = select(User.id).where(User.role == UserRole.doctor)
    # Limit pending reviews to the assigned Programer or the facility queue.
    return stmt.outerjoin(TestResult, TestResult.id == TestReport.source_test_result_id).where(
        func.coalesce(Specimen.origin_cluster_id, Specimen.examining_cluster_id) == facility,
        (TestReport.status == ReportStatus.final)
        | (
            (TestReport.status == ReportStatus.submitted)
            & (
                TestResult.reviewer_id.is_(None)
                | (TestResult.reviewer_id == user.id)
                | TestResult.reviewer_id.in_(legacy)
            )
        ),
    )


def scoped_report(db, report_id, user, lock=True):
    stmt = visible_reports(user).where(TestReport.id == report_id)
    report = db.scalar(stmt.with_for_update(of=TestReport) if lock else stmt)
    if report is None:
        raise HTTPException(404, "Report not found")
    return report


def transition(db, report_id, user, payload, action):
    report = scoped_report(db, report_id, user)
    if report.version != payload.expected_version or report.status == ReportStatus.final:
        raise HTTPException(409, "Stale or final report")
    now = datetime.now(timezone.utc)
    if action == "edit":
        if report.status == ReportStatus.submitted:
            raise HTTPException(409, "Under review")
        if not payload.ai_draft.strip():
            raise HTTPException(422, "Content required")
        report.edited_content = payload.ai_draft.strip()
        report.edited_by_id = user.id
        report.status = ReportStatus.draft
    elif action == "submit":
        if report.status not in (ReportStatus.draft, ReportStatus.edited) or not (
            report.edited_content or report.ai_draft
        ):
            raise HTTPException(409, "Completed draft required")
        report.submitted_by_id = user.id
        report.submitted_at = now
        report.status = ReportStatus.submitted
    else:
        if report.status != ReportStatus.submitted:
            raise HTTPException(409, "Submission required")
        # scoped_report already checked the reviewer against the source result.
        if report.submitted_by_id == user.id:
            raise HTTPException(403, "Unauthorized reviewer")
        if payload.decision == "approve":
            if not (payload.final_content or "").strip():
                raise HTTPException(422, "Final content required")
            report.status = ReportStatus.final
            report.approved_by_id = user.id
            report.approved_at = now
            report.final_content = payload.final_content.strip()
            audit(db, user, db.get(Specimen, report.specimen_id), "report_final")
            from core.databases.models import Patient
            from core.databases.models.workflows import Notification

            patient = db.get(Patient, report.patient_id) if report.patient_id else None
            if patient and patient.user_id and not patient.deleted_at:
                db.add(
                    Notification(
                        recipient_id=patient.user_id, event="report_final", subject_id=report.id
                    )
                )
        else:
            if not (payload.reason or "").strip():
                raise HTTPException(422, "Return reason required")
            report.status = ReportStatus.returned
            report.returned_reason = payload.reason
    report.version += 1
    audit(db, user, report, action, status=report.status.value, version=report.version)
    db.commit()
    return report


def query_guidelines(db: Session, question: str) -> dict:
    results = search_guidelines(question, db=db, top_k=5)
    if not results:
        return {
            "answer": "Informasi tidak ditemukan dalam pedoman yang tersimpan.",
            "citations": [],
            "sources": [],
        }

    citations = []
    sources = []
    chunks = []
    for result in results:
        citation_parts = [result["source"], result["file"]]
        if result["page"] is not None:
            citation_parts.append(f"page {result['page']}")
        citation = ", ".join(part for part in citation_parts if part) or "Source unavailable"
        citations.append(citation)
        source = {"source": result["source"], "file": result["file"]}
        if source not in sources:
            sources.append(source)
        chunks.append(
            {
                "section_title": None,
                "citation": citation,
                "content": result["content"],
                "score": result["score"],
            }
        )

    return {
        "answer": "Informasi yang relevan ditemukan pada pedoman berikut.",
        "citations": citations,
        "sources": sources,
        "chunks": chunks,
    }
