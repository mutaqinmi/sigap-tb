"""Typed projections of the existing v1 response shapes."""

from datetime import date, datetime, time
from uuid import UUID
from typing import Literal
from core.agent.clinical import Reference
from core.agent.intake import IntakeSummary

from pydantic import BaseModel

from core.services.clinical import ReviewRead

from .models.enums import (
    ChangeRequestStatus,
    ComplaintStatus,
    ComplaintTriageLevel,
    IntakeConfirmationStatus,
    SampleBatchStatus,
    SpecimenStatus,
)


class Scan(BaseModel):
    id: UUID
    status: SpecimenStatus
    lab_received_at: datetime | None


class Recollection(BaseModel):
    id: UUID
    specimen_id: UUID
    status: str
    reason: str
    created_at: datetime


class Plan(BaseModel):
    id: UUID | None = None
    exists: bool | None = None
    plan_date: date
    status: str | None = None
    priority_specimen_ids: list[UUID]
    rationale: str | None


class Quota(BaseModel):
    id: UUID | None
    quota_date: date
    daily_limit: int
    used_count: int
    remaining_count: int | None = None


class Batch(BaseModel):
    version: int
    expires_at: datetime | None
    id: UUID
    status: SampleBatchStatus
    specimen_ids: list[UUID] | None = None
    proposed_at: datetime | None = None
    approved_at: datetime | None = None
    dispatched_at: datetime | None = None
    notes: str | None = None


class ComplaintDecision(BaseModel):
    action: Literal["periksa", "darurat"]


class ComplaintRead(BaseModel):
    patient_stage: Literal["terduga", "terindikasi"] | None = None
    guideline_status: Literal["empty", "inactive", "no_match", "available", "unavailable"] | None = None
    related_guidelines: list[Reference] | None = None
    reported_role: str | None = None
    patient_code: str | None = None
    next_action: Literal["periksa", "darurat"] | None = None
    intake: IntakeSummary | None = None
    agent_review: ReviewRead | None = None
    id: UUID
    patient_id: UUID
    patient_name: str | None
    source: str | None
    reported_by_id: UUID | None = None
    thread_id: UUID | None = None
    content: str
    status: ComplaintStatus
    safety_message: str
    review_status: str
    triage_level: ComplaintTriageLevel | None
    triage_notes: str | None = None
    triaged_at: datetime | None
    escalation_destination: str | None
    escalation_reason: str | None = None
    escalated_at: datetime | None
    follow_up_notes: str | None = None
    follow_up_at: datetime | None
    read_by_doctor_at: datetime | None
    created_at: datetime
    updated_at: datetime


class Schedule(BaseModel):
    id: UUID
    medication_name: str
    dose: str | None
    intake_time: time
    start_date: date
    end_date: date | None
    is_active: bool
    notes: str | None = None
    prescription_id: UUID | None = None
    version: int | None = None


class ChangeRequest(BaseModel):
    id: UUID
    schedule_id: UUID
    new_time: time | None
    new_date: date | None
    reason: str
    status: ChangeRequestStatus
    doctor_notes: str | None = None
    reviewed_at: datetime | None = None
    created_at: datetime | None = None


class Confirmation(BaseModel):
    confirmed_role: str | None = None
    id: UUID
    schedule_id: UUID
    confirmation_date: date
    status: IntakeConfirmationStatus
    confirmed_by_id: UUID | None
    confirmed_at: datetime
    notes: str | None


class Monitoring(BaseModel):
    id: UUID
    patient_id: UUID | None = None
    monitoring_date: date
    status: str
    notes: str | None
    monitored_by_id: UUID | None
    created_at: datetime


class Counts(BaseModel):
    taken: int
    missed: int
    postponed: int
    total_confirmations: int


class Adherence(BaseModel):
    patient_id: UUID
    summary: Counts
    schedules: list[Schedule]
    confirmations: list[Confirmation]
    monitoring_notes: list[Monitoring]


class Reminder(BaseModel):
    confirmed_role: str | None = None
    confirmed_at: datetime | None = None
    patient_id: UUID
    patient_name: str
    schedule_id: UUID
    medication_name: str
    dose: str | None
    intake_time: time
    reminder_date: date
    status: str


class Reminders(BaseModel):
    date: date
    reminders: list[Reminder]


class CaseSummary(BaseModel):
    patient_id: UUID
    summary: str
    screening: str
    complaints: str
    medications: str
    laboratory: str
    reports: str
    ai_log_id: int


class Source(BaseModel):
    source: str
    file: str | None


class Chunk(BaseModel):
    section_title: str | None
    citation: str
    content: str
    score: float


class Guidelines(BaseModel):
    answer: str
    citations: list[str]
    sources: list[Source]
    chunks: list[Chunk] = []
