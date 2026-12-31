from datetime import date

from core.databases import responses
from core.databases.engine import get_db
from core.databases.models import DailySamplePlan, LabDailyQuota, User, UserRole
from core.databases.schemas import LabQuotaCreate
from core.services.auth import current_user, require_roles
from core.services.laboran import (
    generate_daily_plan,
    get_or_create_quota,
    require_facility,
)
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

router = APIRouter(
    prefix="/sample-plans",
    tags=["sample-plans"],
    dependencies=[Depends(current_user)],
)


@router.get(
    "/daily",
    dependencies=[Depends(require_roles(UserRole.lab_technician))],
    response_model=responses.Plan,
    response_model_exclude_unset=True,
)
def get_daily_sample_plan(
    plan_date: date,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.lab_technician)),
) -> dict:
    cluster_id = require_facility(user)
    plan = db.scalars(
        select(DailySamplePlan).where(
            DailySamplePlan.cluster_id == cluster_id,
            DailySamplePlan.plan_date == plan_date,
        )
    ).first()
    if plan is None:
        return {
            "exists": False,
            "plan_date": plan_date.isoformat(),
            "priority_specimen_ids": [],
            "rationale": "Rencana harian belum dibuat.",
        }
    return {
        "id": str(plan.id),
        "exists": True,
        "plan_date": plan.plan_date.isoformat(),
        "status": plan.status.value,
        "priority_specimen_ids": plan.priority_specimen_ids,
        "rationale": plan.rationale,
    }


@router.post(
    "/daily/generate",
    dependencies=[Depends(require_roles(UserRole.lab_technician))],
    response_model=responses.Plan,
    response_model_exclude_unset=True,
)
def generate_daily_sample_plan(
    plan_date: date,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.lab_technician)),
) -> dict:
    plan = generate_daily_plan(db, plan_date, user)
    return {
        "id": str(plan.id),
        "plan_date": plan.plan_date.isoformat(),
        "status": plan.status.value,
        "priority_specimen_ids": plan.priority_specimen_ids,
        "rationale": plan.rationale,
    }


@router.get(
    "/quota",
    dependencies=[Depends(require_roles(UserRole.lab_technician))],
    response_model=responses.Quota,
    response_model_exclude_unset=True,
)
def get_daily_testing_quota(
    plan_date: date,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.lab_technician)),
) -> dict:
    cluster_id = require_facility(user)
    quota = db.scalar(
        select(LabDailyQuota).where(
            LabDailyQuota.cluster_id == cluster_id, LabDailyQuota.quota_date == plan_date
        )
    )
    if not quota:
        return {
            "id": None,
            "quota_date": plan_date,
            "daily_limit": 30,
            "used_count": 0,
            "remaining_count": 30,
        }
    return {
        "id": str(quota.id),
        "quota_date": quota.quota_date.isoformat(),
        "daily_limit": quota.daily_limit,
        "used_count": quota.used_count,
        "remaining_count": max(0, quota.daily_limit - quota.used_count),
    }


@router.put(
    "/quota",
    dependencies=[Depends(require_roles(UserRole.lab_technician))],
    response_model=responses.Quota,
    response_model_exclude_unset=True,
)
def set_daily_testing_quota(
    payload: LabQuotaCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.lab_technician)),
) -> dict:
    cluster_id = require_facility(user)
    from core.services.events import audit
    from fastapi import HTTPException

    quota = get_or_create_quota(db, cluster_id, payload.quota_date, payload.daily_limit)
    if payload.daily_limit < quota.used_count:
        raise HTTPException(409, "Limit below existing usage")
    quota.daily_limit = payload.daily_limit
    audit(db, user, quota, "quota_updated", limit=payload.daily_limit)
    db.commit()
    return {
        "id": str(quota.id),
        "quota_date": quota.quota_date.isoformat(),
        "daily_limit": quota.daily_limit,
        "used_count": quota.used_count,
    }
