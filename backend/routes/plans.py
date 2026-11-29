from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import Plan
from backend.utils.response import AppError, success

router = APIRouter(prefix="/api/plans", tags=["Plans"])


def plan_public(plan: Plan) -> dict:
    return {
        "id": plan.id,
        "code": plan.code,
        "name": plan.name,
        "description": plan.description,
        "price": str(plan.price),
        "currency": plan.currency,
        "request_limit": plan.request_limit,
        "max_api_keys": plan.max_api_keys,
        "history_limit": plan.history_limit,
        "duration_days": plan.duration_days,
        "is_active": plan.is_active,
        "is_public": plan.is_public,
        "features": plan.features or [],
        "sort_order": plan.sort_order,
    }


@router.get("")
def list_plans(db: Session = Depends(get_db)):
    plans = db.query(Plan).filter(Plan.is_active == True, Plan.is_public == True).order_by(Plan.sort_order).all()
    return success("Plans retrieved", [plan_public(plan) for plan in plans])


@router.get("/{code}")
def get_plan(code: str, db: Session = Depends(get_db)):
    plan = db.query(Plan).filter(Plan.code == code.lower(), Plan.is_active == True, Plan.is_public == True).first()
    if not plan:
        raise AppError("Plan not found", code=404, error_type="NOT_FOUND")
    return success("Plan retrieved", plan_public(plan))
