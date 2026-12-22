from datetime import date, datetime, time
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from .models.enums import SpecimenStorageMethod, SpecimenTestMethod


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
    test_method: SpecimenTestMethod | None
    collected_at: datetime
    storage_method: SpecimenStorageMethod | None
    origin_cluster_id: UUID | None
    examining_cluster_id: UUID | None
    notes: str | None
