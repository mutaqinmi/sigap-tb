from datetime import date, datetime, time
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .models.enums import (
    AdherenceMonitoringStatus,
    ComplaintTriageLevel,
    Gender,
    IntakeConfirmationStatus,
    MycobacteriumTuberculosisIndication,
    ReportStatus,
    RifampicinResistance,
    ScreeningAnswer,
    SpecimenCategory,
    SpecimenStatus,
    SpecimenStorageMethod,
    SpecimenTestMethod,
    TestMethod,
    TestResultQuantity,
    TestResultStatus,
    UserRole,
)


class UserLogin(BaseModel):
    username: str
    password: str


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    role: UserRole
    username: str
    email: str | None
    full_name: str
    last_login_at: datetime | None


class MeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    user: UserResponse


class SpecimenCreate(BaseModel):
    patient_id: UUID
    test_method: SpecimenTestMethod
    collected_date: date
    collected_time: time
    storage_method: SpecimenStorageMethod
    origin_cluster_id: UUID
    examining_cluster_id: UUID
    notes: str | None
    category: SpecimenCategory


class SpecimenRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    qr_code: str
    patient_id: UUID
    status: SpecimenStatus
    test_method: SpecimenTestMethod | None
    collected_at: datetime
    storage_method: SpecimenStorageMethod | None
    storage_deadline_at: datetime | None
    lab_received_at: datetime | None
    origin_cluster_id: UUID | None
    examining_cluster_id: UUID | None
    notes: str | None
    category: SpecimenCategory | None = None


class PatientRegistration(BaseModel):
    patient_id: UUID | None = None
    name: str
    gender: str
    date_of_birth: date
    phone_number: str
    medical_record_number: str | None = None


class PatientListItem(BaseModel):
    id: UUID
    code: str
    medical_record_number: str | None
    national_id: str | None
    name: str
    gender: str | None
    date_of_birth: date | None
    phone_number: str | None
    stage: str
    has_result: bool


class PatientCreate(BaseModel):
    name: str = Field(max_length=150)
    national_id: str | None = Field(default=None, max_length=255)
    medical_record_number: str | None = Field(default=None, max_length=30)
    gender: Gender | None = None
    date_of_birth: date | None = None
    phone_number: str | None = Field(default=None, max_length=20)
    address: str | None = None
    cluster_id: UUID | None = None

    @model_validator(mode="after")
    def normalize_fields(self) -> "PatientCreate":
        self.name = self.name.strip()
        if not self.name:
            raise ValueError("Patient name must not be empty")
        if self.date_of_birth is not None and self.date_of_birth > date.today():
            raise ValueError("Date of birth cannot be in the future")
        for field in ("national_id", "medical_record_number", "phone_number", "address"):
            value = getattr(self, field)
            if value is not None:
                normalized = value.strip()
                setattr(self, field, normalized or None)
        return self


class PatientUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=150)
    national_id: str | None = Field(default=None, max_length=255)
    medical_record_number: str | None = Field(default=None, max_length=30)
    gender: Gender | None = None
    date_of_birth: date | None = None
    phone_number: str | None = Field(default=None, max_length=20)
    address: str | None = None

    @model_validator(mode="after")
    def normalize_fields(self) -> "PatientUpdate":
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided")
        if "name" in self.model_fields_set and self.name is None:
            raise ValueError("Patient name cannot be null")
        if self.name is not None:
            self.name = self.name.strip()
            if not self.name:
                raise ValueError("Patient name must not be empty")
        if self.date_of_birth is not None and self.date_of_birth > date.today():
            raise ValueError("Date of birth cannot be in the future")
        for field in ("national_id", "medical_record_number", "phone_number", "address"):
            value = getattr(self, field)
            if value is not None:
                normalized = value.strip()
                setattr(self, field, normalized or None)
        return self


class PatientRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID | None
    cluster_id: UUID | None
    medical_record_number: str | None
    national_id: str | None
    name: str
    date_of_birth: date | None
    gender: Gender | None
    address: str | None
    phone_number: str | None
    created_at: datetime
    updated_at: datetime


class PatientScreeningCreate(BaseModel):
    diabetes_mellitus: ScreeningAnswer
    hiv_status: ScreeningAnswer
    smoking: ScreeningAnswer
    passive_smoking: ScreeningAnswer
    previous_tb_treatment: ScreeningAnswer
    last_tb_medication_date: date | None = None
    recent_complaints: str | None = None


class SpecimenRegistrationCreate(BaseModel):
    patient: PatientRegistration
    screening: PatientScreeningCreate
    categories: list[SpecimenCategory]
    test_method: SpecimenTestMethod
    collected_date: date
    collected_time: time
    storage_method: SpecimenStorageMethod
    origin_cluster_id: UUID
    examining_cluster_id: UUID
    notes: str | None = None


class PatientScreeningRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    patient_id: UUID
    diabetes_mellitus: ScreeningAnswer
    hiv_status: ScreeningAnswer
    smoking: ScreeningAnswer
    passive_smoking: ScreeningAnswer
    previous_tb_treatment: ScreeningAnswer
    last_tb_medication_date: date | None
    recent_complaints: str | None
    checked_at: datetime


class SpecimenRegistrationRead(BaseModel):
    patient: dict
    screening: PatientScreeningRead
    specimens: list[SpecimenRead]


class SpecimenEligibilityCreate(BaseModel):
    eligible: bool
    rejection_reason: str | None = None

    @model_validator(mode="after")
    def require_rejection_reason(self) -> "SpecimenEligibilityCreate":
        if self.eligible and self.rejection_reason is not None:
            raise ValueError("Rejection reason is only valid for an ineligible specimen")
        return self


class SpecimenEligibilityCheckRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    specimen_id: UUID
    eligible: bool
    rejection_reason: str | None
    checked_by_id: UUID | None
    checked_at: datetime


class SpecimenEligibilityRead(BaseModel):
    specimen: SpecimenRead
    is_expired: bool | None
    remaining_seconds: int | None
    latest_check: SpecimenEligibilityCheckRead | None = None


class SpecimenScan(BaseModel):
    qr_code: str


class RecollectionRequestCreate(BaseModel):
    reason: str


class LabQuotaRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    cluster_id: UUID
    quota_date: date
    daily_limit: int
    used_count: int


class LabQuotaCreate(BaseModel):
    quota_date: date
    daily_limit: int


class DailySamplePlanRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    cluster_id: UUID
    plan_date: date
    status: str
    priority_specimen_ids: list[str]
    rationale: str | None
    finalized_at: datetime | None


class SampleBatchCreate(BaseModel):
    specimen_ids: list[UUID]
    notes: str | None = None


class SampleBatchApproval(BaseModel):
    approved: bool
    notes: str | None = None


class SampleBatchRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    cluster_id: UUID
    status: str
    proposed_at: datetime
    approved_at: datetime | None
    dispatched_at: datetime | None
    notes: str | None


class TestResultCreate(BaseModel):
    specimen_id: UUID
    exam_date: date
    exam_time: time
    method: TestMethod
    mycobacterium_tuberculosis_indication: MycobacteriumTuberculosisIndication
    quantity: TestResultQuantity | None = None
    rifampicin_resistance: RifampicinResistance | None = None
    result: TestResultStatus
    value: str | None = None
    notes: str | None = None


class TestResultRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    specimen_id: UUID
    patient_id: UUID
    exam_date: date
    exam_time: time
    method: TestMethod
    mycobacterium_tuberculosis_indication: MycobacteriumTuberculosisIndication
    quantity: TestResultQuantity | None
    rifampicin_resistance: RifampicinResistance | None
    result: TestResultStatus
    value: str | None
    notes: str | None
    tested_at: datetime


class ReportDraftCreate(BaseModel):
    test_result_id: UUID


class ReportRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    specimen_id: UUID
    source_test_result_id: UUID | None
    patient_id: UUID | None
    exam_date: date | None
    exam_time: time | None
    method: TestMethod | None
    mycobacterium_tuberculosis_indication: MycobacteriumTuberculosisIndication | None
    quantity: TestResultQuantity | None
    rifampicin_resistance: RifampicinResistance | None
    result: TestResultStatus | None
    value: str | None
    notes: str | None
    entered_by_id: UUID | None
    tested_at: datetime | None
    ai_draft: str | None
    final_content: str | None
    status: ReportStatus
    approved_by_id: UUID | None
    approved_at: datetime | None


class ReportApproval(BaseModel):
    final_content: str


class ReportDraftUpdate(BaseModel):
    ai_draft: str


class GuidelineQuery(BaseModel):
    question: str = None


class ComplaintCreate(BaseModel):
    patient_id: UUID
    content: str

    @model_validator(mode="after")
    def require_content(self) -> "ComplaintCreate":
        if not self.content.strip():
            raise ValueError("Complaint content must not be empty")
        self.content = self.content.strip()
        return self


class ComplaintTriageCreate(BaseModel):
    triage_level: ComplaintTriageLevel
    notes: str | None = None


class ComplaintEscalationCreate(BaseModel):
    destination_facility: str
    reason: str | None = None

    @model_validator(mode="after")
    def require_destination(self) -> "ComplaintEscalationCreate":
        if not self.destination_facility.strip():
            raise ValueError("Destination facility must not be empty")
        return self


class ComplaintFollowUpCreate(BaseModel):
    notes: str | None = None

    @model_validator(mode="after")
    def require_notes(self) -> "ComplaintFollowUpCreate":
        if self.notes is not None and not self.notes.strip():
            raise ValueError("Follow-up notes must not be empty")
        return self


class AdherenceMonitoringCreate(BaseModel):
    monitoring_date: date
    status: AdherenceMonitoringStatus
    notes: str | None = None


class MedicationIntakeConfirmationCreate(BaseModel):
    schedule_id: UUID
    confirmation_date: date
    status: IntakeConfirmationStatus
    notes: str | None = None


class ScheduleChangeRequestCreate(BaseModel):
    new_time: time | None = None
    new_date: date | None = None
    reason: str

    @model_validator(mode="after")
    def require_change_and_reason(self) -> "ScheduleChangeRequestCreate":
        if self.new_time is None and self.new_date is None:
            raise ValueError("A new time or date is required")
        if not self.reason.strip():
            raise ValueError("Reason must not be empty")
        self.reason = self.reason.strip()
        return self


class PatientCaregiverCreate(BaseModel):
    caregiver_user_id: UUID


class ScheduleChangeReviewCreate(BaseModel):
    approved: bool
    doctor_notes: str | None = None
