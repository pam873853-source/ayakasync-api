import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from backend.config import get_settings
from backend.models import Payment, PaymentProof, Plan, RedeemCode, Subscription, User
from backend.services.object_storage import upload_bytes
from backend.services.redeem_service import calculate_discount, money, record_redeem, validate_redeem_code
from backend.utils.response import AppError
from backend.utils.security import generate_order_number
from backend.utils.validators import sanitize_filename, validate_proof_file

PAYMENT_STATUSES = {"PENDING", "WAITING_VERIFICATION", "APPROVED", "REJECTED", "EXPIRED"}


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def payment_public(payment: Payment) -> dict:
    return {
        "id": payment.id,
        "user_id": payment.user_id,
        "plan_id": payment.plan_id,
        "order_number": payment.order_number,
        "amount": str(money(payment.amount)),
        "discount_amount": str(money(payment.discount_amount)),
        "currency": payment.currency,
        "status": payment.status,
        "provider": payment.provider,
        "rejection_reason": payment.rejection_reason,
        "reviewed_at": payment.reviewed_at.isoformat() if payment.reviewed_at else None,
        "paid_at": payment.paid_at.isoformat() if payment.paid_at else None,
        "created_at": payment.created_at.isoformat(),
    }


def proof_public(proof: PaymentProof) -> dict:
    return {
        "id": proof.id,
        "payment_id": proof.payment_id,
        "content_type": proof.content_type,
        "file_size": proof.file_size,
        "original_filename": proof.original_filename,
        "object_url": proof.object_url,
        "created_at": proof.created_at.isoformat(),
    }


def get_plan(db: Session, plan_code: str) -> Plan:
    plan = db.query(Plan).filter(Plan.code == plan_code.lower(), Plan.is_active == True, Plan.is_public == True).first()
    if not plan:
        raise AppError("Plan not found", code=404, error_type="NOT_FOUND")
    return plan


def create_payment(db: Session, user: User, plan_code: str, redeem_code: str | None) -> Payment:
    plan = get_plan(db, plan_code)
    amount = money(plan.price)
    discount = Decimal("0.00")
    redeem: RedeemCode | None = None
    if redeem_code:
        redeem = validate_redeem_code(db, redeem_code, user.id, plan.code, amount, lock=True)
        discount = calculate_discount(redeem, amount)
    total = (amount - discount).quantize(Decimal("0.01"))
    if total < Decimal("0"):
        total = Decimal("0.00")
    payment = Payment(
        user_id=user.id,
        plan_id=plan.id,
        order_number=generate_order_number(),
        amount=total,
        discount_amount=discount,
        currency=plan.currency,
        status="PENDING",
        provider="qr_manual",
        redeem_code_id=redeem.id if redeem else None,
    )
    db.add(payment)
    db.flush()
    if redeem:
        record_redeem(db, redeem, user.id, payment.id, amount, discount)
    return payment


def upload_payment_proof(
    db: Session,
    payment: Payment,
    user: User,
    data: bytes,
    content_type: str,
    original_filename: str,
) -> PaymentProof:
    if payment.user_id != user.id:
        raise AppError("Payment not found", code=404, error_type="NOT_FOUND")
    if payment.status not in {"PENDING", "WAITING_VERIFICATION"}:
        raise AppError("Payment cannot accept proof in current status", code=409, error_type="INVALID_STATE")
    settings = get_settings()
    content_type = content_type.lower().strip()
    original_filename = sanitize_filename(original_filename)
    validate_proof_file(content_type, len(data), settings.max_upload_bytes, original_filename)
    digest = hashlib.sha256(data).hexdigest()
    filename = original_filename
    object_key = f"payment-proofs/{payment.user_id}/{payment.id}/{secrets.token_hex(8)}-{filename}"
    stored = upload_bytes(object_key, data, content_type)
    proof = PaymentProof(
        payment_id=payment.id,
        uploaded_by=user.id,
        object_key=stored.key,
        object_url=stored.url,
        content_type=content_type,
        file_size=len(data),
        sha256=digest,
        original_filename=original_filename,
    )
    db.add(proof)
    payment.status = "WAITING_VERIFICATION"
    db.add(payment)
    db.flush()
    return proof


def mark_paid(db: Session, payment: Payment, user: User) -> Payment:
    if payment.user_id != user.id:
        raise AppError("Payment not found", code=404, error_type="NOT_FOUND")
    if payment.status != "WAITING_VERIFICATION":
        raise AppError("Payment cannot be marked paid before proof upload", code=409, error_type="INVALID_STATE")
    has_proof = db.query(PaymentProof.id).filter(PaymentProof.payment_id == payment.id).first()
    if not has_proof:
        raise AppError("Payment proof is required", code=409, error_type="PROOF_REQUIRED")
    payment.paid_at = utc_now()
    db.add(payment)
    return payment


def reject_payment(db: Session, payment: Payment, admin: User, reason: str) -> Payment:
    payment.status = "REJECTED"
    payment.rejection_reason = reason.strip()
    payment.reviewed_by = admin.id
    payment.reviewed_at = utc_now()
    db.add(payment)
    return payment


def approve_payment(db: Session, payment: Payment, admin: User) -> Payment:
    if payment.status != "WAITING_VERIFICATION":
        raise AppError("Only WAITING_VERIFICATION payments can be approved", code=409, error_type="INVALID_STATE")
    has_proof = db.query(PaymentProof.id).filter(PaymentProof.payment_id == payment.id).first()
    if not has_proof:
        raise AppError("Payment proof is required", code=409, error_type="PROOF_REQUIRED")
    payment.status = "APPROVED"
    payment.reviewed_by = admin.id
    payment.reviewed_at = utc_now()
    if payment.paid_at is None:
        payment.paid_at = utc_now()
    db.add(payment)
    activate_subscription(db, payment)
    return payment


def activate_subscription(db: Session, payment: Payment) -> Subscription:
    plan = db.query(Plan).filter(Plan.id == payment.plan_id).first()
    if not plan:
        raise AppError("Plan not found", code=404, error_type="NOT_FOUND")
    db.query(Subscription).filter(Subscription.user_id == payment.user_id, Subscription.status == "ACTIVE").update(
        {"status": "CANCELLED", "cancelled_at": utc_now()}
    )
    starts_at = utc_now()
    ends_at = starts_at + timedelta(days=plan.duration_days) if plan.duration_days else None
    subscription = Subscription(
        user_id=payment.user_id,
        plan_id=plan.id,
        status="ACTIVE",
        starts_at=starts_at,
        ends_at=ends_at,
    )
    db.add(subscription)
    db.flush()
    return subscription
