from datetime import date, datetime, time
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator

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
    username: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=1, max_length=256)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    role: UserRole
    username: str
    email: str | None
    full_name: str
    cluster_id: UUID | None
    phone_number: str | None
    must_change_password: bool
    facility_name: str | None = None
    patient_ids: list[UUID] = []
    last_login_at: datetime | None


class MeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    user: UserResponse


class SpecimenRegistrationItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    examination_period: Literal["initial", "month_2", "month_5", "additional"] | None = None
    test_method: SpecimenTestMethod
    collected_date: date
    collected_time: time
    storage_method: SpecimenStorageMethod
    origin_cluster_id: UUID
    examining_cluster_id: UUID
    notes: str | None = None
    category: SpecimenCategory


class SpecimenCreate(SpecimenRegistrationItem):
    patient_id: UUID


class SpecimenRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    examination_period: str | None
    screening_id: UUID | None
    display_code: str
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


class PatientListItem(BaseModel):
    id: UUID
    code: str
    medical_record_number: str | None
    clinical_status: str | None
    name: str
    gender: str | None
    date_of_birth: date | None
    phone_number: str | None
    stage: str
    has_result: bool


class PatientCreate(BaseModel):
    name: str = Field(max_length=150)
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    email: EmailStr | None = Field(None, max_length=150)
    national_id: str | None = Field(None, pattern=r"^[0-9]{16}$")
    medical_record_number: str | None = Field(default=None, max_length=30)
    gender: Gender | None = None
    date_of_birth: date | None = None
    phone_number: str | None = Field(None, pattern=r"^\+?[0-9]{7,15}$")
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
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    email: EmailStr | None = Field(None, max_length=150)
    national_id: str | None = Field(None, pattern=r"^[0-9]{16}$")
    medical_record_number: str | None = Field(default=None, max_length=30)
    gender: Gender | None = None
    date_of_birth: date | None = None
    phone_number: str | None = Field(None, pattern=r"^\+?[0-9]{7,15}$")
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
    email: str | None
    code: str
    clinical_status: str | None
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
    model_config = ConfigDict(extra="forbid")
    diabetes_mellitus: ScreeningAnswer = ScreeningAnswer.unknown
    hiv_status: ScreeningAnswer = ScreeningAnswer.unknown
    smoking: ScreeningAnswer = ScreeningAnswer.unknown
    passive_smoking: ScreeningAnswer = ScreeningAnswer.unknown
    previous_tb_treatment: ScreeningAnswer = ScreeningAnswer.unknown
    previous_treatment_status: (
        Literal["never", "completed", "interrupted", "ongoing", "unknown"] | None
    ) = None
    last_treatment_period: Literal["lt_5_years", "gte_5_years", "unknown"] | None = None
    last_tb_medication_date: date | None = None
    recent_complaints: str | None = None
    symptoms: list[str] | None = None
    other_symptom: str | None = None

    @model_validator(mode="after")
    def validate_history(self):
        symptoms = self.symptoms or []
        if ("none" in symptoms and len(symptoms) > 1) or (
            "other" in symptoms and not (self.other_symptom or "").strip()
        ):
            raise ValueError("Invalid symptoms")
        if self.previous_treatment_status == "never" and (
            self.last_treatment_period
            or self.last_tb_medication_date
            or self.previous_tb_treatment == ScreeningAnswer.yes
        ):
            raise ValueError("Conflicting treatment history")
        if (
            self.previous_treatment_status in ("interrupted", "ongoing", "completed")
            and self.previous_tb_treatment == ScreeningAnswer.no
        ):
            raise ValueError("Conflicting treatment history")
        if self.last_tb_medication_date and self.last_tb_medication_date > date.today():
            raise ValueError("Invalid history date")
        return self


class ExistingPatient(BaseModel):
    model_config = ConfigDict(extra="forbid")
    patient_id: UUID


class SpecimenRegistrationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    patient: ExistingPatient | PatientCreate
    screening: PatientScreeningCreate | None = None
    screening_id: UUID | None = None
    specimens: list[SpecimenRegistrationItem] = Field(min_length=1, max_length=50)

    @model_validator(mode="before")
    @classmethod
    def legacy_categories(cls, data):
        if isinstance(data, dict) and "categories" in data and "specimens" not in data:
            data = data.copy()
            item = {
                k: data.pop(k)
                for k in SpecimenRegistrationItem.model_fields
                if k in data and k != "category"
            }
            data["specimens"] = (
                [dict(item, category=c) for c in data.pop("categories") or []]
                if isinstance(data["categories"], list)
                else []
            )
            if isinstance(data.get("patient"), dict) and data["patient"].get("patient_id") is None:
                data["patient"] = {k: v for k, v in data["patient"].items() if k != "patient_id"}
        return data

    @model_validator(mode="after")
    def one_screening(self):
        if (self.screening is None) == (self.screening_id is None):
            raise ValueError("Provide exactly one screening")
        return self


class PatientScreeningRead(PatientScreeningCreate):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    patient_id: UUID
    version: int
    source_id: UUID | None
    reported_by_user_id: UUID | None
    reported_at: datetime | None
    reported_role: str | None
    checked_by_id: UUID | None
    checked_at: datetime
    verified_at: datetime | None
    correction_notes: str | None


class RegisteredPatient(BaseModel):
    id: UUID
    code: str
    name: str
    gender: Gender | None
    date_of_birth: date | None
    phone_number: str | None
    medical_record_number: str | None


class SpecimenRegistrationRead(BaseModel):
    patient: RegisteredPatient
    screening: PatientScreeningRead
    specimens: list[SpecimenRead]


class SpecimenEligibilityCreate(BaseModel):
    eligible: bool
    container_intact: bool
    label_match: bool
    sufficient_volume: bool
    storage_compliant: bool
    rejection_reason: str | None = None

    @model_validator(mode="after")
    def require_rejection_reason(self) -> "SpecimenEligibilityCreate":
        if self.eligible and not all(
            (
                self.container_intact,
                self.label_match,
                self.sufficient_volume,
                self.storage_compliant,
            )
        ):
            raise ValueError("Failed checklist")
        if not self.eligible and not (self.rejection_reason or "").strip():
            raise ValueError("Rejection reason required")
        if self.eligible and self.rejection_reason is not None:
            raise ValueError("Rejection reason is only valid for an ineligible specimen")
        return self


class SpecimenEligibilityCheckRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    specimen_id: UUID
    eligible: bool
    container_intact: bool | None
    label_match: bool | None
    sufficient_volume: bool | None
    storage_compliant: bool | None
    rejection_reason: str | None
    checked_by_id: UUID | None
    checked_at: datetime


class LabReviewer(BaseModel):
    id: UUID
    full_name: str


class SpecimenEligibilityRead(BaseModel):
    patient_code: str | None = None
    reviewers: list[LabReviewer] = Field(default_factory=list)
    specimen: SpecimenRead
    is_expired: bool | None
    remaining_seconds: int | None
    latest_check: SpecimenEligibilityCheckRead | None = None


class SpecimenScan(BaseModel):
    qr_code: str = Field(min_length=1, max_length=64)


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
    daily_limit: int = Field(ge=0, le=1000000)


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
    specimen_ids: list[UUID] = Field(min_length=1, max_length=500)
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
    model_config = ConfigDict(extra="forbid")
    technical_outcome: Literal["valid", "invalid", "error", "no_result"] = "valid"
    reviewer_id: UUID | None = None
    previous_attempt_id: UUID | None = None
    specimen_id: UUID
    exam_date: date
    exam_time: time
    method: TestMethod
    mycobacterium_tuberculosis_indication: MycobacteriumTuberculosisIndication | None = None
    quantity: TestResultQuantity | None = None
    rifampicin_resistance: RifampicinResistance | None = None
    result: TestResultStatus
    value: str | None = Field(None, max_length=100)
    notes: str | None = None

    @model_validator(mode="after")
    def assay(self):
        indication = self.mycobacterium_tuberculosis_indication
        if self.result == TestResultStatus.invalid:
            if (
                indication not in (None, MycobacteriumTuberculosisIndication.invalid)
                or self.quantity
                or self.rifampicin_resistance
            ):
                raise ValueError("Invalid technical failure")
            if self.technical_outcome == "valid":
                if "technical_outcome" in self.model_fields_set:
                    raise ValueError("Outcome mismatch")
                self.technical_outcome = "invalid"
            self.mycobacterium_tuberculosis_indication = MycobacteriumTuberculosisIndication.invalid
        else:
            expected = (
                MycobacteriumTuberculosisIndication.not_detected
                if self.result == TestResultStatus.negative
                else MycobacteriumTuberculosisIndication.detected
            )
            if self.technical_outcome != "valid" or indication != expected:
                raise ValueError("Outcome mismatch")
            if self.result == TestResultStatus.negative and (
                self.quantity or self.rifampicin_resistance
            ):
                raise ValueError("Conflicting negative result")
            if (
                self.result == TestResultStatus.rif_resistant
                and self.rifampicin_resistance != RifampicinResistance.detected
            ):
                raise ValueError("Resistance mismatch")
        if self.method != TestMethod.tcm and (
            self.rifampicin_resistance or self.quantity or self.result == TestResultStatus.trace
        ):
            raise ValueError("TCM only")
        return self


class TestResultRead(BaseModel):
    version: int
    technical_outcome: str | None
    previous_attempt_id: UUID | None
    reviewer_id: UUID | None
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
    version: int
    source_version: int
    edited_content: str | None
    submitted_by_id: UUID | None
    submitted_at: datetime | None
    returned_reason: str | None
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


class Version(BaseModel):
    expected_version: int = Field(ge=1)


class ReportApproval(Version):
    decision: Literal["approve", "reject"]
    final_content: str | None = None
    reason: str | None = None


class ReportDraftUpdate(Version):
    ai_draft: str


class GuidelineQuery(BaseModel):
    question: str = Field(min_length=1, max_length=2000)


class ComplaintCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    patient_id: UUID
    content: str = Field(min_length=1, max_length=4000)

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
    destination_facility: UUID
    reason: str | None = None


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


class ScheduleChangeRequestCreate(Version):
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
