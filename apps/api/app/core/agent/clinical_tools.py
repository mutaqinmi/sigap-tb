"""Bound read tools. The planner cannot supply database keys or arbitrary queries."""

from datetime import UTC, datetime
from typing import Literal

from core.agent.retriever import intake_terms, search_guidelines
from core.databases.models import (
    Complaint,
    MedicationSchedule,
    PatientScreening,
    ReportStatus,
    TestReport,
    UserRole,
)
from core.databases.models import MedicationIntakeConfirmation as Confirmation
from core.databases.models.workflows import (
    Prescription,
    Treatment,
)
from core.services.patient_access import get_accessible_patient
from core.services.specimens import WIB
from core.services.visits import candidate_slots, upcoming
from fastapi import HTTPException
from sqlalchemy import select

Read = Literal[
    "patient_context",
    "screenings",
    "lab_results",
    "prescriptions",
    "adherence",
    "complaints",
    "schedule",
    "slots",
    "guidelines",
    "drug_information",
    "interactions",
]
STAFF = (UserRole.doctor, UserRole.tb_programmer)


def check_access(db, actor, complaint):
    if not actor or not actor.is_active or actor.deleted_at or actor.must_change_password:
        raise HTTPException(403, "Inactive actor")
    if actor.role not in STAFF and actor.id != complaint.reported_by_id:
        raise HTTPException(403, "Invalid reporter")
    return get_accessible_patient(db, complaint.patient_id, actor, staff_roles=STAFF)


def read_tool(db, actor, complaint, name: Read, topic: str) -> dict:
    patient = check_access(db, actor, complaint)
    pid = patient.id
    now = datetime.now(UTC)
    today = now.astimezone(WIB).date()
    if name == "patient_context":
        return {"has_facility": patient.cluster_id is not None}
    if name in ("interactions", "drug_information"):
        return {"unavailable": "no_validated_source"}
    if name == "guidelines":
        hits = search_guidelines(intake_terms(complaint.content) or topic, db=db, intake=True)
        return {
            "references": [
                {
                    "chunk_id": hit["id"],
                    "citation": hit["source"],
                    "version": hit["version"],
                    "page": hit["page"],
                }
                for hit in hits
            ]
        }
    if name == "screenings":
        stmt = (
            select(PatientScreening.checked_at)
            .where(PatientScreening.patient_id == pid)
            .order_by(PatientScreening.checked_at.desc())
        )
    elif name == "lab_results":
        stmt = (
            select(TestReport.exam_date)
            .where(
                TestReport.patient_id == pid,
                TestReport.status == ReportStatus.final,
            )
            .order_by(TestReport.exam_date.desc().nulls_last())
        )
    elif name == "prescriptions":
        stmt = (
            select(Prescription.end_date)
            .join(Treatment)
            .where(
                Treatment.patient_id == pid,
                Treatment.status == "active",
                Prescription.discontinued_at.is_(None),
                Prescription.start_date <= today,
                Prescription.end_date >= today,
            )
            .order_by(Prescription.end_date)
        )
    elif name == "adherence":
        stmt = (
            select(Confirmation.status)
            .join(MedicationSchedule)
            .where(
                MedicationSchedule.patient_id == pid,
            )
            .order_by(Confirmation.confirmation_date.desc(), Confirmation.confirmed_at.desc())
        )
    elif name == "complaints":
        stmt = (
            select(Complaint.status)
            .where(
                Complaint.patient_id == pid,
                Complaint.id != complaint.id,
            )
            .order_by(Complaint.created_at.desc())
        )
    elif name == "schedule":
        return {"items": upcoming(db, patient)}
    elif name == "slots":
        return {"items": candidate_slots(db, patient)}
    else:
        raise ValueError("Unknown tool")
    return {
        "items": [
            getattr(v, "value", str(v)) if v is not None else None
            for v in db.scalars(stmt.limit(5))
        ]
    }
