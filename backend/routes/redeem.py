from decimal import Decimal

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.middleware.api_auth import current_user
from backend.models import Plan, User
from backend.schemas.redeem import RedeemValidate
from backend.services import redeem_service
from backend.utils.response import AppError, success

router = APIRouter(prefix="/api/redeem", tags=["Redeem"])


@router.post("/validate")
def validate_redeem(payload: RedeemValidate, db: Session = Depends(get_db), user: User = Depends(current_user)):
    amount = Decimal(payload.amount) if payload.amount is not None else None
    if amount is None:
        if not payload.plan_code:
            raise AppError("plan_code or amount is required", code=400, error_type="BAD_REQUEST")
        plan = db.query(Plan).filter(Plan.code == payload.plan_code.lower(), Plan.is_active == True).first()
        if not plan:
            raise AppError("Plan not found", code=404, error_type="NOT_FOUND")
        amount = redeem_service.money(plan.price)
    try:
        result = redeem_service.preview_redeem(db, payload.code, user.id, payload.plan_code, amount)
    except ValueError as exc:
        raise AppError(str(exc), code=400, error_type="INVALID_REDEEM_CODE") from exc
    return success("Redeem code valid", result)
