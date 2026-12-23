from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.databases.engine import get_db
from core.databases.models import TestResult, User, UserRole
from core.databases.schemas import TestResultCreate
from core.services.auth import current_user, require_roles
from core.services.laboran import enter_test_result, require_facility

router = APIRouter(
    prefix="/test-results",
    tags=["test-results"],
    dependencies=[Depends(current_user)],
)


@router.post("", dependencies=[Depends(require_roles(UserRole.lab_technician))])
def enter_test_result_route(
    payload: TestResultCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.lab_technician)),
) -> dict:
    result = enter_test_result(db, payload, user)
    return {
        "id": str(result.id),
        "specimen_id": str(result.specimen_id),
        "patient_id": str(result.patient_id),
        "method": result.method.value,
        "result": result.result.value,
        "mycobacterium_tuberculosis_indication": result.mycobacterium_tuberculosis_indication.value,
        "quantity": result.quantity.value if result.quantity else None,
        "rifampicin_resistance": result.rifampicin_resistance.value if result.rifampicin_resistance else None,
        "value": result.value,
        "notes": result.notes,
        "tested_at": result.tested_at.isoformat(),
    }


@router.get(
    "/{result_id}",
    dependencies=[Depends(require_roles(UserRole.lab_technician, UserRole.doctor))],
)
def get_test_result(
    result_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.lab_technician, UserRole.doctor)),
) -> dict:
    result = db.get(TestResult, result_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Test result not found")
    if user.role == UserRole.lab_technician:
        from core.databases.models import Specimen
        specimen = db.get(Specimen, result.specimen_id)
        if specimen is None or specimen.examining_cluster_id != require_facility(user):
            raise HTTPException(status_code=404, detail="Test result not found")
    return {
        "id": str(result.id),
        "specimen_id": str(result.specimen_id),
        "patient_id": str(result.patient_id),
        "method": result.method.value,
        "result": result.result.value,
        "mycobacterium_tuberculosis_indication": result.mycobacterium_tuberculosis_indication.value,
        "quantity": result.quantity.value if result.quantity else None,
        "rifampicin_resistance": result.rifampicin_resistance.value if result.rifampicin_resistance else None,
        "value": result.value,
        "notes": result.notes,
        "tested_at": result.tested_at.isoformat(),
    }


@router.get(
    "",
    dependencies=[Depends(require_roles(UserRole.lab_technician))],
)
def list_test_results(
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.lab_technician)),
) -> list[dict]:
    cluster_id = require_facility(user)
    from core.databases.models import Specimen
    results = list(
        db.scalars(
            select(TestResult)
            .join(Specimen, TestResult.specimen_id == Specimen.id)
            .where(Specimen.examining_cluster_id == cluster_id)
            .order_by(TestResult.tested_at.desc())
        )
    )
    return [
        {
            "id": str(result.id),
            "specimen_id": str(result.specimen_id),
            "method": result.method.value,
            "result": result.result.value,
            "tested_at": result.tested_at.isoformat(),
        }
        for result in results
    ]
