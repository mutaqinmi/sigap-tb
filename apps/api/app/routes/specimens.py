from io import BytesIO

import qrcode
from fastapi import APIRouter, Depends, Path
from fastapi.responses import StreamingResponse

from core.services.auth import current_user

router = APIRouter(
    prefix="/specimens",
    tags=["specimens"]
)

@router.get(
    "/{specimen_id}/qrcode",
    response_class=StreamingResponse,
    dependencies=[Depends(current_user)],
)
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
