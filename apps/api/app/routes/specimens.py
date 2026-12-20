from io import BytesIO
from uuid import UUID

import qrcode
from fastapi import APIRouter, Depends, Path
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from core.services.specimens import create_specimen, get_specimen
from core.databases.engine import get_db
from core.databases.models.specimens import Specimen
from core.databases.schemas import SpecimenCreate, SpecimenRead
from core.services.auth import current_user

router = APIRouter(
    prefix="/specimens",
    tags=["specimens"],
    dependencies=[Depends(current_user)],
)


@router.post("",response_model=SpecimenRead,status_code=201,)
def create_specimen_route(specimen_data: SpecimenCreate,db: Session = Depends(get_db),) -> Specimen:
    return create_specimen(db, specimen_data)

@router.get("/{specimen_id}",response_model=SpecimenRead,)
def get_specimen_route(specimen_id: UUID,db: Session = Depends(get_db),) -> Specimen:
    return get_specimen(db, specimen_id)

@router.get("/{specimen_id}/detail", )