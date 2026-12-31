from uuid import UUID

from core.databases import responses
from core.databases.engine import get_db
from core.databases.models import (
    AiLog,
    AIType,
    Complaint,
    MedicationSchedule,
    Patient,
    PatientScreening,
    TestReport,
    TestResult,
    User,
    UserRole,
)
from core.services.auth import current_user, require_roles
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

router = APIRouter(
    prefix="/case-summaries",
    tags=["case-summaries"],
    dependencies=[Depends(current_user)],
)


@router.post(
    "/patients/{patient_id}",
    dependencies=[
        Depends(
            require_roles(
                UserRole.tb_programmer,
                UserRole.doctor,
            )
        )
    ],
    response_model=responses.CaseSummary,
    response_model_exclude_unset=True,
)
def summarize_patient_case(
    patient_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.tb_programmer, UserRole.doctor)),
) -> dict:
    patient = db.get(Patient, patient_id)
    if patient is None or patient.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Patient not found")
    if user.cluster_id is not None and patient.cluster_id != user.cluster_id:
        raise HTTPException(status_code=404, detail="Patient not found")

    screening = db.scalars(
        select(PatientScreening)
        .where(PatientScreening.patient_id == patient_id)
        .order_by(PatientScreening.checked_at.desc())
        .limit(1)
    ).first()
    complaints = db.scalars(
        select(Complaint)
        .where(Complaint.patient_id == patient_id)
        .order_by(Complaint.created_at.desc())
        .limit(5)
    ).all()
    schedules = db.scalars(
        select(MedicationSchedule)
        .where(
            MedicationSchedule.patient_id == patient_id,
            MedicationSchedule.is_active.is_(True),
        )
        .order_by(MedicationSchedule.start_date.desc())
    ).all()
    test_results = db.scalars(
        select(TestResult)
        .where(TestResult.patient_id == patient_id)
        .order_by(TestResult.tested_at.desc())
        .limit(5)
    ).all()
    reports = db.scalars(
        select(TestReport)
        .where(TestReport.patient_id == patient_id)
        .order_by(TestReport.updated_at.desc())
        .limit(5)
    ).all()

    screening_summary = "Belum ada skrining."
    if screening is not None:
        screening_summary = (
            f"DM: {screening.diabetes_mellitus.value}; "
            f"HIV: {screening.hiv_status.value}; "
            f"Merokok: {screening.smoking.value}; "
            f"Paparan perokok: {screening.passive_smoking.value}; "
            f"Riwayat pengobatan TB: {screening.previous_tb_treatment.value}."
        )
    medication_summary = (
        ", ".join(
            f"{schedule.medication_name} {schedule.dose or ''}".strip() for schedule in schedules
        )
        if schedules
        else "Tidak ada jadwal obat aktif."
    )
    complaint_summary = (
        ", ".join(
            f"{complaint.content[:120]} ({complaint.status.value})" for complaint in complaints
        )
        if complaints
        else "Tidak ada keluhan tercatat."
    )
    laboratory_summary = (
        ", ".join(f"{result.method.value}: {result.result.value}" for result in test_results)
        if test_results
        else "Belum ada hasil uji."
    )
    report_summary = (
        ", ".join(f"{report.status.value}" for report in reports)
        if reports
        else "Belum ada laporan pemeriksaan."
    )
    summary = (
        f"Pasien {patient.name}. "
        f"Skrining: {screening_summary} "
        f"Keluhan: {complaint_summary} "
        f"Obat aktif: {medication_summary}. "
        f"Hasil laboratorium: {laboratory_summary}. "
        f"Status laporan: {report_summary}. "
        "Ringkasan ini bukan diagnosis dan perlu validasi tenaga kesehatan."
    )

    ai_log = AiLog(
        log_type=AIType.doctor_summary,
        user_id=user.id,
        model="deterministic-case-summary",
        input=f"patient_id={patient_id}",
        output=summary,
    )
    db.add(ai_log)
    db.commit()
    db.refresh(ai_log)
    return {
        "patient_id": str(patient_id),
        "summary": summary,
        "screening": screening_summary,
        "complaints": complaint_summary,
        "medications": medication_summary,
        "laboratory": laboratory_summary,
        "reports": report_summary,
        "ai_log_id": ai_log.id,
    }
