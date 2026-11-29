from pathlib import Path

from fastapi import APIRouter, Depends, File, Request, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from backend.config import get_settings
from backend.database import get_db
from backend.middleware.api_auth import current_session, current_user, verify_csrf
from backend.models import Payment, PaymentProof, User
from backend.schemas.payment import PaymentCreate
from backend.services import payment_service
from backend.services.admin_service import log_admin
from backend.utils.response import AppError, success

router = APIRouter(prefix="/api/payments", tags=["Payments"])


def get_owned_payment(db: Session, payment_id: int, user: User) -> Payment:
    payment = db.query(Payment).filter(Payment.id == payment_id, Payment.user_id == user.id).first()
    if not payment:
        raise AppError("Payment not found", code=404, error_type="NOT_FOUND")
    return payment


@router.post("")
def create_payment(payload: PaymentCreate, request: Request, db: Session = Depends(get_db), user: User = Depends(current_user)):
    verify_csrf(request, current_session(request, db))
    try:
        payment = payment_service.create_payment(db, user, payload.plan_code, payload.redeem_code)
        db.commit()
        db.refresh(payment)
    except ValueError as exc:
        db.rollback()
        raise AppError(str(exc), code=400, error_type="BAD_REQUEST") from exc
    return success("Payment created", payment_service.payment_public(payment))


@router.get("/mine")
def my_payments(user: User = Depends(current_user), db: Session = Depends(get_db)):
    payments = db.query(Payment).filter(Payment.user_id == user.id).order_by(Payment.created_at.desc()).all()
    return success("Payments retrieved", [payment_service.payment_public(payment) for payment in payments])


@router.get("/qr-code")
def payment_qr_code():
    path = Path(get_settings().qr_code_path)
    if not path.is_file():
        raise AppError("Payment QR code asset is not configured", code=404, error_type="QR_CODE_NOT_FOUND")
    return FileResponse(path, media_type="image/png", filename="ayaka-qr.png")


@router.get("/{payment_id}")
def get_payment(payment_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    payment = get_owned_payment(db, payment_id, user)
    proofs = db.query(PaymentProof).filter(PaymentProof.payment_id == payment.id).order_by(PaymentProof.created_at.desc()).all()
    data = payment_service.payment_public(payment)
    data["proofs"] = [payment_service.proof_public(proof) for proof in proofs]
    return success("Payment retrieved", data)


@router.post("/{payment_id}/upload-proof")
async def upload_proof(
    payment_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    file: UploadFile = File(...),
):
    verify_csrf(request, current_session(request, db))
    payment = get_owned_payment(db, payment_id, user)
    settings = get_settings()
    data = await file.read(settings.max_upload_bytes + 1)
    try:
        proof = payment_service.upload_payment_proof(
            db,
            payment,
            user,
            data,
            file.content_type or "application/octet-stream",
            file.filename or "proof",
        )
        db.commit()
        db.refresh(proof)
    except ValueError as exc:
        db.rollback()
        raise AppError(str(exc), code=400, error_type="BAD_REQUEST") from exc
    return success("Payment proof uploaded", payment_service.proof_public(proof))


@router.post("/{payment_id}/paid")
def mark_paid(payment_id: int, request: Request, db: Session = Depends(get_db), user: User = Depends(current_user)):
    verify_csrf(request, current_session(request, db))
    payment = get_owned_payment(db, payment_id, user)
    payment_service.mark_paid(db, payment, user)
    log_admin(db, None, "payment_waiting_verification", "payment", payment.id, {"user_id": user.id, "order_number": payment.order_number}, request.client.host if request.client else None)
    db.commit()
    db.refresh(payment)
    return success("Payment marked as paid and waiting for verification", payment_service.payment_public(payment))
