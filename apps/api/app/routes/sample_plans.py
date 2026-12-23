from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.databases.engine import get_db
from core.databases.models import DailySamplePlan, LabDailyQuota, User, UserRole
from core.databases.schemas import LabQuotaCreate
from core.services.auth import current_user, require_roles
from core.services.laboran import generate_daily_plan, get_or_create_quota, require_facility

router = APIRouter(
    prefix="/sample-plans",
    tags=["sample-plans"],
    dependencies=[Depends(current_user)],
)


@router.get("/daily", dependencies=[Depends(require_roles(UserRole.lab_technician))])
def get_daily_sample_plan(plan_date: date,db: Session = Depends(get_db),user: User = Depends(require_roles(UserRole.lab_technician)),) -> dict:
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


@router.post("/daily/generate",dependencies=[Depends(require_roles(UserRole.lab_technician))],)
def generate_daily_sample_plan(plan_date: date,db: Session = Depends(get_db),user: User = Depends(require_roles(UserRole.lab_technician)),) -> dict:
    plan = generate_daily_plan(db, plan_date, user)
    return {
        "id": str(plan.id),
        "plan_date": plan.plan_date.isoformat(),
        "status": plan.status.value,
        "priority_specimen_ids": plan.priority_specimen_ids,
        "rationale": plan.rationale,
    }


@router.get("/quota", dependencies=[Depends(require_roles(UserRole.lab_technician))])
def get_daily_testing_quota(plan_date: date,db: Session = Depends(get_db),user: User = Depends(require_roles(UserRole.lab_technician)),) -> dict:
    cluster_id = require_facility(user)
    quota = get_or_create_quota(db, cluster_id, plan_date)
    return {
        "id": str(quota.id),
        "quota_date": quota.quota_date.isoformat(),
        "daily_limit": quota.daily_limit,
        "used_count": quota.used_count,
        "remaining_count": max(0, quota.daily_limit - quota.used_count),
    }


@router.put("/quota", dependencies=[Depends(require_roles(UserRole.lab_technician))])
def set_daily_testing_quota(payload: LabQuotaCreate,db: Session = Depends(get_db),user: User = Depends(require_roles(UserRole.lab_technician)),) -> dict:
    cluster_id = require_facility(user)
    if payload.daily_limit < 1:
        from fastapi import HTTPException
        raise HTTPException(status_code=422, detail="Daily limit must be at least 1")
    quota = db.scalars(
        select(LabDailyQuota).where(
            LabDailyQuota.cluster_id == cluster_id,
            LabDailyQuota.quota_date == payload.quota_date,
        )
    ).first()
    if quota is None:
        quota = get_or_create_quota(db, cluster_id, payload.quota_date, payload.daily_limit)
    else:
        quota.daily_limit = payload.daily_limit
        db.commit()
        db.refresh(quota)
    return {
        "id": str(quota.id),
        "quota_date": quota.quota_date.isoformat(),
        "daily_limit": quota.daily_limit,
        "used_count": quota.used_count,
    }
