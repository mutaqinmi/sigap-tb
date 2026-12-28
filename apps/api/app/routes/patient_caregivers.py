from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.databases.engine import get_db
from core.databases.models import PatientCaregiver, User, UserRole
from core.databases.schemas import PatientCaregiverCreate
from core.services.auth import current_user, require_roles
from core.services.patient_access import get_accessible_patient

router = APIRouter(
    prefix="/patients",
    tags=["patient-caregivers"],
    dependencies=[Depends(current_user)],
)

ASSIGNMENT_ROLES = (UserRole.tb_programmer, UserRole.admin)


@router.get(
    "/{patient_id}/caregivers",
    dependencies=[Depends(require_roles(*ASSIGNMENT_ROLES))],
)
def list_patient_caregivers(
    patient_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*ASSIGNMENT_ROLES)),
) -> list[dict]:
    get_accessible_patient(
        db, patient_id, user, staff_roles=ASSIGNMENT_ROLES
    )
    caregivers = db.execute(
        select(PatientCaregiver, User)
        .join(User, User.id == PatientCaregiver.caregiver_user_id)
        .where(
            PatientCaregiver.patient_id == patient_id,
            User.is_active.is_(True),
            User.deleted_at.is_(None),
        )
        .order_by(User.full_name)
    ).all()
    return [
        {
            "user_id": str(caregiver.id),
            "username": caregiver.username,
            "full_name": caregiver.full_name,
            "is_caregiver": caregiver.is_caregiver,
            "assigned_at": assignment.created_at.isoformat(),
        }
        for assignment, caregiver in caregivers
    ]


@router.post(
    "/{patient_id}/caregivers",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles(*ASSIGNMENT_ROLES))],
)
def assign_patient_caregiver(
    patient_id: UUID,
    payload: PatientCaregiverCreate,
    response: Response,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*ASSIGNMENT_ROLES)),
) -> dict:
    get_accessible_patient(
        db, patient_id, user, staff_roles=ASSIGNMENT_ROLES
    )
    caregiver = db.get(User, payload.caregiver_user_id)
    if (
        caregiver is None
        or caregiver.deleted_at is not None
        or not caregiver.is_active
        or caregiver.role != UserRole.caregiver
    ):
        raise HTTPException(status_code=404, detail="Caregiver account not found")

    assignment = db.get(
        PatientCaregiver,
        {
            "patient_id": patient_id,
            "caregiver_user_id": caregiver.id,
        },
    )
    if caregiver.is_caregiver is False:
        caregiver.is_caregiver = True
        db.flush()
    if assignment is not None:
        response.status_code = status.HTTP_200_OK
    else:
        assignment = PatientCaregiver(
            patient_id=patient_id,
            caregiver_user_id=caregiver.id,
            assigned_by_id=user.id,
        )
        db.add(assignment)
    db.commit()
    db.refresh(assignment)

    return {
        "patient_id": str(assignment.patient_id),
        "caregiver_user_id": str(assignment.caregiver_user_id),
        "assigned_by_id": str(assignment.assigned_by_id)
        if assignment.assigned_by_id
        else None,
        "created_at": assignment.created_at.isoformat(),
    }


@router.delete(
    "/{patient_id}/caregivers/{caregiver_user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_roles(*ASSIGNMENT_ROLES))],
)
def remove_patient_caregiver(
    patient_id: UUID,
    caregiver_user_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*ASSIGNMENT_ROLES)),
) -> None:
    get_accessible_patient(
        db, patient_id, user, staff_roles=ASSIGNMENT_ROLES
    )
    assignment = db.get(
        PatientCaregiver,
        {
            "patient_id": patient_id,
            "caregiver_user_id": caregiver_user_id,
        },
    )
    if assignment is None:
        raise HTTPException(status_code=404, detail="Caregiver assignment not found")
    db.delete(assignment)
    db.commit()
