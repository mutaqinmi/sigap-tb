from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from core.databases.engine import get_db
from core.databases.models import User, UserRole
from core.databases.schemas import RecollectionRequestCreate, SpecimenScan
from core.services.auth import current_user, require_roles
from core.services.laboran import request_recollection, scan_specimen

router = APIRouter(
    prefix="/sample-intake",
    tags=["sample-intake"],
    dependencies=[Depends(current_user)],
)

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
