from core.databases import responses
from core.databases.engine import get_db
from core.databases.models import UserRole
from core.databases.schemas import GuidelineQuery
from core.services.auth import current_user, require_roles
from core.services.laboran import query_guidelines
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

router = APIRouter(
    prefix="/guidelines",
    tags=["guidelines"],
    dependencies=[Depends(current_user)],
)


@router.post(
    "/query",
    dependencies=[
        Depends(
            require_roles(
                UserRole.lab_technician,
                UserRole.tb_programmer,
                UserRole.doctor,
            )
        )
    ],
    response_model=responses.Guidelines,
    response_model_exclude_unset=True,
)
def query_tb_guidelines(
    payload: GuidelineQuery,
    db: Session = Depends(get_db),
) -> dict:
    if not payload.question.strip():
        from fastapi import HTTPException

        raise HTTPException(status_code=422, detail="Question is required")
    return query_guidelines(db, payload.question)
