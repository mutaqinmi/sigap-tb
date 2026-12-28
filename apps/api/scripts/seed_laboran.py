from datetime import date, datetime, timedelta, timezone
import sys
from uuid import uuid4
from pathlib import Path

from sqlalchemy import select

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.databases.engine import SessionLocal
from app.core.databases.models import (
    Cluster,
    ClusterType,
    LabDailyQuota,
    MedicationSchedule,
    Patient,
    PatientCaregiver,
    PatientScreening,
    ScreeningAnswer,
    SpecimenCategory,
    Specimen,
    SpecimenStatus,
    SpecimenStorageMethod,
    SpecimenTestMethod,
    User,
    UserRole,
)
from app.core.services.auth import hasher


WIB = timezone(timedelta(hours=7))


def seed_laboran() -> dict:
    with SessionLocal() as db:
        cluster = db.scalars(
            select(Cluster).where(Cluster.name == "Puskesmas Harapan")
        ).first()
        if cluster is None:
            cluster = Cluster(
                id=uuid4(),
                name="Puskesmas Harapan",
                type=ClusterType.primary_care_center,
                address="Jl. Kesehatan No. 1",
            )
            db.add(cluster)
            db.flush()

        laboran = db.scalars(
            select(User).where(User.username == "laboran1")
        ).first()
        if laboran is None:
            laboran = User(
                id=uuid4(),
                cluster_id=cluster.id,
                role=UserRole.lab_technician,
                username="laboran1",
                full_name="Laboran Demo",
                hashed_password=hasher.hash("laboran123"),
                is_active=True,
            )
            db.add(laboran)

        patient = db.scalars(
            select(Patient).where(Patient.medical_record_number == "RM-SEED-001")
        ).first()
        if patient is None:
            patient = Patient(
                id=uuid4(),
                cluster_id=cluster.id,
                medical_record_number="RM-SEED-001",
                name="Pasien Demo TB",
                date_of_birth=date(1990, 1, 15),
            )
            db.add(patient)
            db.flush()

        patient_user = db.scalars(
            select(User).where(User.username == "pasien_demo")
        ).first()
        if patient_user is None:
            patient_user = User(
                id=uuid4(),
                role=UserRole.patient,
                username="pasien_demo",
                full_name="Pasien Demo",
                hashed_password=hasher.hash("pasien123"),
                is_active=True,
            )
            db.add(patient_user)
            db.flush()
        elif patient_user.role != UserRole.patient:
            raise ValueError("pasien_demo is already used by a non-patient")
        else:
            patient_user.is_active = True
            patient_user.is_caregiver = False
        if patient.user_id not in (None, patient_user.id):
            raise ValueError("Seed patient is already linked to another user")
        patient.user_id = patient_user.id

        seeded_caregivers = []
        for username, full_name in (
            ("pendamping_demo", "Pendamping Demo 1"),
            ("pendamping_demo_2", "Pendamping Demo 2"),
        ):
            caregiver = db.scalars(
                select(User).where(User.username == username)
            ).first()
            if caregiver is None:
                caregiver = User(
                    id=uuid4(),
                    cluster_id=cluster.id,
                    role=UserRole.caregiver,
                    username=username,
                    full_name=full_name,
                    hashed_password=hasher.hash("pendamping123"),
                    is_active=True,
                    is_caregiver=True,
                )
                db.add(caregiver)
                db.flush()
            elif caregiver.role != UserRole.caregiver:
                raise ValueError(f"{username} is already used by a non-caregiver")
            else:
                caregiver.cluster_id = cluster.id
                caregiver.is_caregiver = True
                caregiver.is_active = True

            assignment = db.get(
                PatientCaregiver,
                {
                    "patient_id": patient.id,
                    "caregiver_user_id": caregiver.id,
                },
            )
            if assignment is None:
                db.add(
                    PatientCaregiver(
                        patient_id=patient.id,
                        caregiver_user_id=caregiver.id,
                    )
                )
            seeded_caregivers.append(caregiver)

        demo_schedule = db.scalars(
            select(MedicationSchedule).where(
                MedicationSchedule.patient_id == patient.id,
                MedicationSchedule.medication_name == "OAT Demo",
            )
        ).first()
        if demo_schedule is None:
            db.add(
                MedicationSchedule(
                    patient_id=patient.id,
                    medication_name="OAT Demo",
                    dose="1 dosis",
                    intake_time=time(8, 0),
                    start_date=date.today(),
                    is_active=True,
                    notes="Jadwal demo untuk pengujian API.",
                )
            )

        existing_screening = db.scalars(
            select(PatientScreening).where(PatientScreening.patient_id == patient.id).limit(1)
        ).first()
        if existing_screening is None:
            db.add(
                PatientScreening(
                    id=uuid4(),
                    patient_id=patient.id,
                    diabetes_mellitus=ScreeningAnswer.no,
                    hiv_status=ScreeningAnswer.unknown,
                    smoking=ScreeningAnswer.no,
                    passive_smoking=ScreeningAnswer.yes,
                    previous_tb_treatment=ScreeningAnswer.unknown,
                    checked_by_id=laboran.id,
                )
            )

        now = datetime.now(WIB)
        specimen_specs = [
            ("SP-REFRIGERATED", now - timedelta(hours=5), SpecimenStorageMethod.refrigerator, SpecimenCategory.morning),
            ("SP-ROOM", now - timedelta(hours=20), SpecimenStorageMethod.room_temperature, SpecimenCategory.spot),
            ("SP-EXPIRED", now - timedelta(hours=30), SpecimenStorageMethod.room_temperature, SpecimenCategory.spot),
        ]
        seeded_specimens = []
        for qr_code, collected_at, storage_method, category in specimen_specs:
            specimen = db.scalars(
                select(Specimen).where(Specimen.qr_code == qr_code)
            ).first()
            if specimen is None:
                specimen_id = uuid4()
                duration = (
                    timedelta(days=7)
                    if storage_method == SpecimenStorageMethod.refrigerator
                    else timedelta(hours=24)
                )
                specimen = Specimen(
                    id=specimen_id,
                    qr_code=qr_code,
                    patient_id=patient.id,
                    origin_cluster_id=cluster.id,
                    examining_cluster_id=cluster.id,
                    created_by_id=laboran.id,
                    status=SpecimenStatus.received,
                    collected_at=collected_at,
                    lab_received_at=now,
                    received_by_id=laboran.id,
                    test_method=SpecimenTestMethod.tcm,
                    storage_method=storage_method,
                    storage_deadline_at=collected_at + duration,
                    category=category,
                    notes="Data demo untuk pengujian fitur Laboran.",
                )
                db.add(specimen)
                db.flush()
            seeded_specimens.append(specimen)

        today = date.today()
        quota = db.scalars(
            select(LabDailyQuota).where(
                LabDailyQuota.cluster_id == cluster.id,
                LabDailyQuota.quota_date == today,
            )
        ).first()
        if quota is None:
            db.add(
                LabDailyQuota(
                    id=uuid4(),
                    cluster_id=cluster.id,
                    quota_date=today,
                    daily_limit=30,
                    used_count=0,
                )
            )

        db.commit()
        return {
            "cluster": cluster.name,
            "laboran_username": laboran.username,
            "laboran_password": "laboran123",
            "patient_username": patient_user.username,
            "patient_password": "pasien123",
            "caregiver_usernames": [caregiver.username for caregiver in seeded_caregivers],
            "caregiver_password": "pendamping123",
            "patient_id": str(patient.id),
            "specimen_ids": [str(specimen.id) for specimen in seeded_specimens],
        }


if __name__ == "__main__":
    print(seed_laboran())
