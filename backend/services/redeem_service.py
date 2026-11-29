import base64
import hashlib
import io
import secrets
from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP

from backend.models import RedeemCode, RedeemHistory
from backend.utils.security import generate_redeem_code

PERCENT = Decimal("100")
ZERO = Decimal("0.00")


def money(value) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def normalize_code(code: str) -> str:
    return code.strip().upper()


def calculate_discount(code: RedeemCode, amount: Decimal) -> Decimal:
    if code.discount_type == "PERCENTAGE":
        discount = amount * money(code.discount_value) / PERCENT
    else:
        discount = money(code.discount_value)
    if discount > amount:
        discount = amount
    if discount < ZERO:
        discount = ZERO
    return discount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def applicable_to_plan(code: RedeemCode, plan_code: str | None) -> bool:
    plans = code.applicable_plans or []
    if not plans:
        return True
    if plan_code is None:
        return False
    return plan_code.lower() in {str(p).lower() for p in plans}


def generate_unique_redeem_code(db) -> str:
    for _ in range(20):
        code = generate_redeem_code()
        exists = db.query(RedeemCode.id).filter(RedeemCode.code == code).first()
        if not exists:
            return code
    raise RuntimeError("Unable to generate unique redeem code")


def validate_redeem_code(db, code: str, user_id: int, plan_code: str | None, amount: Decimal, lock: bool = False) -> RedeemCode:
    normalized = normalize_code(code)
    query = db.query(RedeemCode).filter(RedeemCode.code == normalized)
    if lock:
        query = query.with_for_update()
    redeem = query.first()
    if not redeem:
        raise ValueError("Redeem code not found")
    if not redeem.is_active:
        raise ValueError("Redeem code is inactive")
    if redeem.expires_at is not None:
        expires = redeem.expires_at
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=timezone.utc)
        if expires <= utc_now():
            raise ValueError("Redeem code is expired")
    if redeem.max_uses is not None and redeem.used_count >= redeem.max_uses:
        raise ValueError("Redeem code usage limit reached")
    if redeem.per_user_limit is not None:
        used_by_user = (
            db.query(RedeemHistory.id)
            .filter(RedeemHistory.redeem_code_id == redeem.id, RedeemHistory.user_id == user_id)
            .count()
        )
        if used_by_user >= redeem.per_user_limit:
            raise ValueError("Redeem code usage limit reached for this user")
    if not applicable_to_plan(redeem, plan_code):
        raise ValueError("Redeem code is not applicable to this plan")
    return redeem


def preview_redeem(db, code: str, user_id: int, plan_code: str | None, amount: Decimal) -> dict:
    amount = money(amount)
    redeem = validate_redeem_code(db, code, user_id, plan_code, amount, lock=False)
    discount = calculate_discount(redeem, amount)
    return {
        "code": redeem.code,
        "discount_type": redeem.discount_type,
        "discount_value": str(money(redeem.discount_value)),
        "discount_amount": str(discount),
        "amount_before": str(amount),
        "amount_after": str((amount - discount).quantize(Decimal("0.01"))),
    }


def record_redeem(db, redeem: RedeemCode, user_id: int, payment_id: int | None, amount_before: Decimal, discount_amount: Decimal) -> RedeemHistory:
    amount_after = (money(amount_before) - money(discount_amount)).quantize(Decimal("0.01"))
    if amount_after < ZERO:
        amount_after = ZERO
    history = RedeemHistory(
        redeem_code_id=redeem.id,
        user_id=user_id,
        payment_id=payment_id,
        discount_amount=money(discount_amount),
        amount_before=money(amount_before),
        amount_after=amount_after,
    )
    db.add(history)
    redeem.used_count = int(redeem.used_count or 0) + 1
    db.add(redeem)
    return history
