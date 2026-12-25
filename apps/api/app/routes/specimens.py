from io import BytesIO
from uuid import UUID

import qrcode
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from core.databases.engine import get_db
from core.databases.models import Specimen, User
from core.databases.schemas import (
    SpecimenCreate,
    SpecimenEligibilityCreate,
    SpecimenEligibilityRead,
    SpecimenRead,
    SpecimenRegistrationCreate,
    SpecimenRegistrationRead,
)
from core.services.auth import current_lab_technician, current_user
from core.services.specimens import (
    create_specimen,
    get_specimen,
    get_specimen_eligibility,
    list_lab_specimens,
    record_specimen_eligibility,
    register_patient_and_specimens,
)

router = APIRouter(
    prefix="/specimens",
    tags=["specimens"],
    dependencies=[Depends(current_user)],
)


@router.post("", response_model=SpecimenRead, status_code=201)
def create_specimen_route(specimen_data: SpecimenCreate,db: Session = Depends(get_db),) -> Specimen:
    return create_specimen(db, specimen_data)


@router.post("/registration", response_model=SpecimenRegistrationRead, status_code=201)
def register_patient_specimens_route(
    payload: SpecimenRegistrationCreate,
    db: Session = Depends(get_db),
    user: User = Depends(current_lab_technician),
) -> dict:
    return register_patient_and_specimens(db, payload, user)


@router.get("", response_model=list[SpecimenEligibilityRead])
def list_specimens_for_lab(db: Session = Depends(get_db),user: User = Depends(current_lab_technician),) -> list[dict]:
    if user.cluster_id is None:
        raise HTTPException(status_code=403, detail="Laboran facility is not configured")
    return [
        get_specimen_eligibility(specimen)
        for specimen in list_lab_specimens(db, user.cluster_id)
    ]


@router.get("/{specimen_id}", response_model=SpecimenRead)
def get_specimen_route(specimen_id: UUID,db: Session = Depends(get_db),) -> Specimen:
    return get_specimen(db, specimen_id)


@router.get("/{specimen_id}/eligibility", response_model=SpecimenEligibilityRead)
def get_specimen_eligibility_route(specimen_id: UUID,db: Session = Depends(get_db),user: User = Depends(current_lab_technician),) -> dict:
    specimen = get_specimen(db, specimen_id)
    if specimen.examining_cluster_id != user.cluster_id:
        raise HTTPException(status_code=404, detail="Specimen not found")
    return get_specimen_eligibility(specimen)


@router.post("/{specimen_id}/eligibility",response_model=SpecimenEligibilityRead,)
def check_specimen_eligibility_route(specimen_id: UUID,check_data: SpecimenEligibilityCreate,db: Session = Depends(get_db),user: User = Depends(current_lab_technician),) -> dict:
    specimen = get_specimen(db, specimen_id)
    if specimen.examining_cluster_id != user.cluster_id:
        raise HTTPException(status_code=404, detail="Specimen not found")
    check = record_specimen_eligibility(db, specimen, check_data, user)
    result = get_specimen_eligibility(specimen)
    result["latest_check"] = check
    return result


@router.get("/{specimen_id}/qrcode")
def get_specimen_qr_code(specimen_id: UUID,db: Session = Depends(get_db),) -> StreamingResponse:
    specimen = get_specimen(db, specimen_id)
    qr = qrcode.QRCode(box_size=10, border=4)
    qr.add_data(str(specimen.id))
    qr.make(fit=True)

    output = BytesIO()
    qr.make_image(fill_color="black", back_color="white").save(output, format="PNG")
    output.seek(0)
    return StreamingResponse(output,media_type="image/png",headers={"Cache-Control": "no-store"},)
