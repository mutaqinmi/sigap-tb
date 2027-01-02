from datetime import date, datetime
from uuid import UUID

from sqlalchemy import (
    JSON,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    Uuid,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base
from .enums import Gender, ScreeningAnswer, _enum


class Patient(Base):
    __tablename__ = "patients"
    email: Mapped[str | None] = mapped_column(String(150))
    code: Mapped[str] = mapped_column(
        String(36), unique=True, server_default=text("gen_random_uuid()::text")
    )
    clinical_status: Mapped[str | None]
    stage: Mapped[str] = mapped_column(server_default="terduga")

    __table_args__ = (
        CheckConstraint("stage IN ('terduga', 'terindikasi')", name="ck_patients_stage"),
        Index("ix_patients_cluster_id", "cluster_id"),
        Index("ix_patients_name", "name"),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    user_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), unique=True
    )
    cluster_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("clusters.id", ondelete="SET NULL")
    )
    medical_record_number: Mapped[str | None] = mapped_column(String(30), unique=True)
    national_id: Mapped[str | None] = mapped_column(String(255), unique=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    date_of_birth: Mapped[date | None] = mapped_column(Date)
    gender: Mapped[Gender | None] = mapped_column(_enum(Gender, "gender"))
    address: Mapped[str | None] = mapped_column(Text)
    phone_number: Mapped[str | None] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class PatientCaregiver(Base):
    __tablename__ = "patient_caregivers"
    __table_args__ = (Index("ix_patient_caregivers_caregiver_user_id", "caregiver_user_id"),)

    patient_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("patients.id", ondelete="CASCADE"),
        primary_key=True,
    )
    caregiver_user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    assigned_by_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class PatientScreening(Base):
    __tablename__ = "patient_screenings"
    version: Mapped[int] = mapped_column(server_default="1")
    source_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("patient_screenings.id", name="fk_screening_source"), unique=True
    )
    reported_by_user_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", name="fk_screening_reporter")
    )
    reported_role: Mapped[str | None]
    reported_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    correction_notes: Mapped[str | None]
    previous_treatment_status: Mapped[str | None]
    last_treatment_period: Mapped[str | None]
    symptoms: Mapped[list[str] | None] = mapped_column(JSON)
    other_symptom: Mapped[str | None]

    __table_args__ = (
        Index("ix_patient_screenings_patient_id", "patient_id"),
        Index("ix_patient_screenings_checked_at", "checked_at"),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    patient_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("patients.id", ondelete="CASCADE"),
        nullable=False,
    )
    diabetes_mellitus: Mapped[ScreeningAnswer] = mapped_column(
        _enum(ScreeningAnswer, "screening_answer"),
        nullable=False,
    )
    hiv_status: Mapped[ScreeningAnswer] = mapped_column(
        _enum(ScreeningAnswer, "screening_answer"),
        nullable=False,
    )
    smoking: Mapped[ScreeningAnswer] = mapped_column(
        _enum(ScreeningAnswer, "screening_answer"),
        nullable=False,
    )
    passive_smoking: Mapped[ScreeningAnswer] = mapped_column(
        _enum(ScreeningAnswer, "screening_answer"),
        nullable=False,
    )
    previous_tb_treatment: Mapped[ScreeningAnswer] = mapped_column(
        _enum(ScreeningAnswer, "screening_answer"),
        nullable=False,
        server_default=text("'tidak_diketahui'"),
    )
    last_tb_medication_date: Mapped[date | None] = mapped_column(Date)
    recent_complaints: Mapped[str | None] = mapped_column(Text)
    checked_by_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
    )
    checked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )


class RegistrationKey(Base):
    __tablename__ = "registration_keys"
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), primary_key=True)
    key: Mapped[str] = mapped_column(String(128), primary_key=True)
