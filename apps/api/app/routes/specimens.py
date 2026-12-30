from io import BytesIO
from uuid import UUID

import qrcode
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from core.databases.engine import get_db
from core.databases.models import Specimen, User, UserRole
from core.databases.schemas import (
    SpecimenCreate,
    SpecimenEligibilityCreate,
    SpecimenEligibilityRead,
    SpecimenRead,
    SpecimenRegistrationCreate,
    SpecimenRegistrationRead,
)
from core.services.auth import current_lab_technician, current_user, require_roles
from core.services.specimens import (
    create_specimen,
    get_specimen,
    get_specimen_eligibility,
    list_lab_specimens,
    record_specimen_eligibility,
    register_patient_and_specimens,
)
from core.services.laboran import request_recollection, scan_specimen
from core.databases.schemas import RecollectionRequestCreate, SpecimenScan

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


@router.get("/{qr_code}", response_model=SpecimenRead)
def get_specimen_route(qr_code: str, db: Session = Depends(get_db)) -> Specimen:
    return get_specimen(db, qr_code)


@router.get("/{qr_code}/eligibility", response_model=SpecimenEligibilityRead)
def get_specimen_eligibility_route(
    qr_code: str,
    db: Session = Depends(get_db),
    user: User = Depends(current_lab_technician),
) -> dict:
    specimen = get_specimen(db, qr_code)
    if specimen.examining_cluster_id != user.cluster_id:
        raise HTTPException(status_code=404, detail="Specimen not found")
    return get_specimen_eligibility(specimen)


@router.post("/{qr_code}/eligibility", response_model=SpecimenEligibilityRead)
def check_specimen_eligibility_route(
    qr_code: str,
    check_data: SpecimenEligibilityCreate,
    db: Session = Depends(get_db),
    user: User = Depends(current_lab_technician),
) -> dict:
    specimen = get_specimen(db, qr_code)
    if specimen.examining_cluster_id != user.cluster_id:
        raise HTTPException(status_code=404, detail="Specimen not found")
    check = record_specimen_eligibility(db, specimen, check_data, user)
    result = get_specimen_eligibility(specimen)
    result["latest_check"] = check
    return result

@router.post("/scan", dependencies=[Depends(require_roles(UserRole.lab_technician))])
def scan_specimen_qr(payload: SpecimenScan,db: Session = Depends(get_db),user: User = Depends(require_roles(UserRole.lab_technician)),) -> dict:
    specimen = scan_specimen(db, payload.qr_code, user)
    return {
        "id": str(specimen.id),
        "status": specimen.status.value,
        "lab_received_at": specimen.lab_received_at.isoformat() if specimen.lab_received_at else None,
    }


@router.post("/{specimen_id}/recollection",dependencies=[Depends(require_roles(UserRole.lab_technician))],)
def request_specimen_recollection(specimen_id: UUID,payload: RecollectionRequestCreate,db: Session = Depends(get_db),user: User = Depends(require_roles(UserRole.lab_technician)),) -> dict:
    request = request_recollection(db, specimen_id, payload.reason, user)
    return {
        "id": str(request.id),
        "specimen_id": str(request.specimen_id),
        "status": request.status.value,
        "reason": request.reason,
        "created_at": request.created_at.isoformat(),
    }