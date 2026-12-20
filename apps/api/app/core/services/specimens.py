import qrcode
from io import BytesIO
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy.orm import Session
from fastapi.responses import StreamingResponse

from core.databases.models import Cluster, Patient, Specimen
from core.databases.schemas import SpecimenCreate

WIB = timezone(timedelta(hours=7))


def create_specimen(db: Session, specimen_data: SpecimenCreate) -> Specimen:
    """Validasi relasi, simpan spesimen, lalu kaitkan QR dengan UUID-nya."""
    patient = db.get(Patient, specimen_data.patient_id)
    if patient is None or patient.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Patient not found")

    for cluster_id in (specimen_data.origin_cluster_id, specimen_data.examining_cluster_id,):
        if db.get(Cluster, cluster_id) is None:
            raise HTTPException(status_code=404, detail="Health facility not found")

    specimen_id = uuid4()
    specimen = Specimen(
        id=specimen_id,
        qr_code=f"SIGAP-TB:SPUTUM:{specimen_id}",
        patient_id=specimen_data.patient_id,
        test_method=specimen_data.test_method,
        collected_at=datetime.combine(
            specimen_data.collected_date,
            specimen_data.collected_time,
            tzinfo=WIB,
        ),
        storage_method=specimen_data.storage_method,
        origin_cluster_id=specimen_data.origin_cluster_id,
        examining_cluster_id=specimen_data.examining_cluster_id,
        notes=specimen_data.notes,
    )
    db.add(specimen)
    db.commit()
    db.refresh(specimen)

    qr = qrcode.QRCode(box_size=10, border=4)
    qr.add_data(f"SIGAP-TB:SPUTUM:{specimen_id}")
    qr.make(fit=True)

    image = qr.make_image(fill_color="black", back_color="white")
    output = BytesIO()
    image.save(output, format="PNG")
    output.seek(0)

    return StreamingResponse(
        output,
        media_type="image/png",
        headers={"Cache-Control": "no-store"},
    )


def get_specimen(db: Session, specimen_id: UUID) -> Specimen:
    """Ambil satu spesimen berdasarkan UUID atau kembalikan 404."""
    specimen = db.get(Specimen, specimen_id)
    if specimen is None or specimen.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Specimen not found")
    return specimen
