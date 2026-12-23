from datetime import date, datetime, time
from uuid import UUID

from pydantic import BaseModel, ConfigDict, model_validator

from .models.enums import SpecimenStatus, SpecimenStorageMethod, SpecimenTestMethod


class UserLogin(BaseModel):
    username: str
    password: str


class USerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int


class SpecimenCreate(BaseModel):
    patient_id: UUID
    test_method: SpecimenTestMethod
    collected_date: date
    collected_time: time
    storage_method: SpecimenStorageMethod
    origin_cluster_id: UUID
    examining_cluster_id: UUID
    notes: str | None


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
