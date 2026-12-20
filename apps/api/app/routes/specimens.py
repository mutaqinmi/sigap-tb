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
    tags=["specimens"]
)


@router.post("",response_model=SpecimenRead,status_code=201,dependencies=[Depends(current_user)],)
def create_specimen_route(specimen_data: SpecimenCreate,db: Session = Depends(get_db),) -> Specimen:
    return create_specimen(db, specimen_data)


@router.get("/{specimen_id}",response_model=SpecimenRead,dependencies=[Depends(current_user)],)
def get_specimen_route(specimen_id: UUID,db: Session = Depends(get_db),) -> Specimen:
    return get_specimen(db, specimen_id)


@router.get("/{specimen_id}/qrcode",response_class=StreamingResponse,dependencies=[Depends(current_user)],)
def specimen_qrcode(specimen_id: str = Path(min_length=1, max_length=64)):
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
