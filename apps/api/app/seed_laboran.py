from datetime import date, datetime, time, timedelta, timezone
from uuid import uuid4

from sqlalchemy import select

from core.databases.engine import SessionLocal
from core.databases.models import (
    Cluster,
    ClusterType,
    GuidelineChunk,
    GuidelineDocument,
    LabDailyQuota,
    Patient,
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
from core.services.auth import hasher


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

        document = db.scalars(
            select(GuidelineDocument).where(
                GuidelineDocument.source_code == "KEMENKES_TB",
                GuidelineDocument.version == "demo-2026",
            )
        ).first()
        if document is None:
            document = GuidelineDocument(
                id=uuid4(),
                title="Pedoman Penanganan Tuberkulosis",
                source_code="KEMENKES_TB",
                version="demo-2026",
                publisher="Kementerian Kesehatan Republik Indonesia",
                source_url=None,
                published_at=date(2026, 1, 1),
                is_active=True,
            )
            db.add(document)
            db.flush()

            db.add_all(
                [
                    GuidelineChunk(
                        id=uuid4(),
                        document_id=document.id,
                        chunk_number=1,
                        section_title="Kelayakan spesimen dahak",
                        content="Dahak kurang volume perlu pengambilan ulang. Volume yang kurang dapat tidak layak untuk pemeriksaan.",
                        citation="Pedoman TB demo-2026, Bab Spesimen, Bagian Kelayakan",
                    ),
                    GuidelineChunk(
                        id=uuid4(),
                        document_id=document.id,
                        chunk_number=2,
                        section_title="Batas simpan spesimen",
                        content="Spesimen pada suhu ruang memiliki batas simpan 24 jam dan spesimen dalam lemari es memiliki batas simpan 7 hari.",
                        citation="Pedoman TB demo-2026, Bab Spesimen, Bagian Penyimpanan",
                    ),
                    GuidelineChunk(
                        id=uuid4(),
                        document_id=document.id,
                        chunk_number=3,
                        section_title="Batuk kering",
                        content="Pasien dengan batuk kering tanpa dahak dapat dilanjutkan ke pemeriksaan rontgen sesuai penilaian tenaga kesehatan.",
                        citation="Pedoman TB demo-2026, Bab Skrining, Bagian Batuk Kering",
                    ),
                ]
            )

        db.commit()
        return {
            "cluster": cluster.name,
            "laboran_username": laboran.username,
            "laboran_password": "laboran123",
            "patient_id": str(patient.id),
            "specimen_ids": [str(specimen.id) for specimen in seeded_specimens],
        }


if __name__ == "__main__":
    print(seed_laboran())
