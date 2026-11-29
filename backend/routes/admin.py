from datetime import datetime

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from backend.config import get_settings
from backend.database import get_db
from backend.middleware.api_auth import current_session, require_admin, verify_csrf
from backend.models import AdminLog, APIEndpoint, APIKey, Payment, PaymentProof, Plan, RedeemCode, RedeemHistory, Subscription, SystemSetting, User
from backend.schemas.admin import AdminUserUpdate, SystemSettingUpdate
from backend.schemas.endpoint import EndpointCreate, EndpointUpdate
from backend.schemas.payment import PaymentReject
from backend.schemas.plan import PlanUpdate
from backend.schemas.redeem import RedeemCreate, RedeemGenerate, RedeemUpdate
from backend.services import payment_service, redeem_service, statistics_service
from backend.services.admin_service import log_admin
from backend.services.ai_service import ai_provider_configured
from backend.services.downloader_service import download_provider_status
from backend.services.object_storage import object_storage_configured
from backend.services.spotify_service import spotify_configured
from backend.services.api_key_service import key_public
from backend.services.auth_service import user_public
from backend.services.endpoint_service import create_endpoint, endpoint_public, update_endpoint
from backend.services.payment_service import payment_public, proof_public
from backend.utils.response import AppError, success

router = APIRouter(prefix="/api/admin", tags=["Admin"])


def csrf(request: Request, db: Session, admin: User) -> None:
    verify_csrf(request, current_session(request, db))


def admin_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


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


def redeem_public(code: RedeemCode) -> dict:
    return {
        "id": code.id,
        "code": code.code,
        "discount_type": code.discount_type,
        "discount_value": str(code.discount_value),
        "applicable_plans": code.applicable_plans or [],
        "max_uses": code.max_uses,
        "per_user_limit": code.per_user_limit,
        "used_count": code.used_count,
        "expires_at": code.expires_at.isoformat() if code.expires_at else None,
        "is_active": code.is_active,
        "created_at": code.created_at.isoformat(),
    }


@router.get("/dashboard")
def admin_dashboard(db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    return success("Admin dashboard retrieved", statistics_service.overview(db))


@router.get("/users")
def admin_users(db: Session = Depends(get_db), admin: User = Depends(require_admin), q: str | None = None, limit: int = Query(default=50, ge=1, le=200), offset: int = Query(default=0, ge=0)):
    query = db.query(User)
    if q:
        like = f"%{q.lower()}%"
        query = query.filter((User.username.ilike(like)) | (User.email.ilike(like)) | (User.display_name.ilike(like)))
    users = query.order_by(User.created_at.desc()).offset(offset).limit(limit).all()
    return success("Users retrieved", [user_public(user) for user in users], extra_meta={"limit": limit, "offset": offset})


@router.get("/users/{user_id}")
def admin_user(user_id: int, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise AppError("User not found", code=404, error_type="NOT_FOUND")
    keys = db.query(APIKey).filter(APIKey.user_id == user.id).all()
    subs = db.query(Subscription).filter(Subscription.user_id == user.id).all()
    payments = db.query(Payment).filter(Payment.user_id == user.id).order_by(Payment.created_at.desc()).all()
    return success(
        "User retrieved",
        {
            "user": user_public(user),
            "api_keys": [key_public(key) for key in keys],
            "subscriptions": [{"id": s.id, "plan_id": s.plan_id, "status": s.status, "starts_at": s.starts_at.isoformat(), "ends_at": s.ends_at.isoformat() if s.ends_at else None} for s in subs],
            "payments": [payment_public(payment) for payment in payments],
        },
    )


@router.patch("/users/{user_id}")
def admin_update_user(user_id: int, payload: AdminUserUpdate, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    csrf(request, db, admin)
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise AppError("User not found", code=404, error_type="NOT_FOUND")
    if payload.role is not None:
        if payload.role not in {"user", "admin", "owner"}:
            raise AppError("Invalid role", code=400, error_type="BAD_REQUEST")
        user.role = payload.role
    if payload.is_active is not None:
        user.is_active = payload.is_active
    if payload.is_suspended is not None:
        user.is_suspended = payload.is_suspended
    if payload.must_change_password is not None:
        user.must_change_password = payload.must_change_password
    db.add(user)
    log_admin(db, admin.id, "update_user", "user", user.id, payload.model_dump(), admin_ip(request))
    db.commit()
    db.refresh(user)
    return success("User updated", user_public(user))


@router.post("/users/{user_id}/suspend")
def admin_suspend_user(user_id: int, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    csrf(request, db, admin)
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise AppError("User not found", code=404, error_type="NOT_FOUND")
    user.is_suspended = True
    db.add(user)
    log_admin(db, admin.id, "suspend_user", "user", user.id, {}, admin_ip(request))
    db.commit()
    return success("User suspended", user_public(user))


@router.delete("/users/{user_id}")
def admin_delete_user(user_id: int, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_admin), confirm: bool = Query(default=False)):
    csrf(request, db, admin)
    if not confirm:
        raise AppError("Confirmation is required", code=400, error_type="CONFIRMATION_REQUIRED")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise AppError("User not found", code=404, error_type="NOT_FOUND")
    if user.id == admin.id:
        raise AppError("Cannot delete current admin", code=400, error_type="BAD_REQUEST")
    log_admin(db, admin.id, "delete_user", "user", user.id, {"username": user.username}, admin_ip(request))
    db.delete(user)
    db.commit()
    return success("User deleted", {})


@router.get("/users/{user_id}/activity")
def admin_user_activity(user_id: int, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    logs = db.query(AdminLog).filter(AdminLog.entity_type == "user", AdminLog.entity_id == str(user_id)).order_by(AdminLog.created_at.desc()).limit(100).all()
    return success("User activity retrieved", [{"id": log.id, "action": log.action, "metadata": log.admin_metadata, "created_at": log.created_at.isoformat()} for log in logs])


@router.get("/endpoints")
def admin_endpoints(db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    endpoints = db.query(APIEndpoint).order_by(APIEndpoint.category, APIEndpoint.sort_order, APIEndpoint.name).all()
    return success("Endpoints retrieved", [endpoint_public(endpoint) for endpoint in endpoints])


@router.post("/endpoints")
def admin_create_endpoint(payload: EndpointCreate, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    csrf(request, db, admin)
    endpoint = create_endpoint(db, payload.model_dump(), admin)
    log_admin(db, admin.id, "create_endpoint", "api_endpoint", endpoint.id, payload.model_dump(), admin_ip(request))
    db.commit()
    db.refresh(endpoint)
    return success("Endpoint created", endpoint_public(endpoint))


@router.patch("/endpoints/{endpoint_id}")
def admin_update_endpoint(endpoint_id: int, payload: EndpointUpdate, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    csrf(request, db, admin)
    endpoint = db.query(APIEndpoint).filter(APIEndpoint.id == endpoint_id).first()
    if not endpoint:
        raise AppError("Endpoint not found", code=404, error_type="NOT_FOUND")
    update_endpoint(db, endpoint, payload.model_dump(exclude_unset=True))
    log_admin(db, admin.id, "update_endpoint", "api_endpoint", endpoint.id, payload.model_dump(exclude_unset=True), admin_ip(request))
    db.commit()
    db.refresh(endpoint)
    return success("Endpoint updated", endpoint_public(endpoint))


@router.delete("/endpoints/{endpoint_id}")
def admin_delete_endpoint(endpoint_id: int, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    csrf(request, db, admin)
    endpoint = db.query(APIEndpoint).filter(APIEndpoint.id == endpoint_id).first()
    if not endpoint:
        raise AppError("Endpoint not found", code=404, error_type="NOT_FOUND")
    log_admin(db, admin.id, "delete_endpoint", "api_endpoint", endpoint.id, {"slug": endpoint.slug}, admin_ip(request))
    db.delete(endpoint)
    db.commit()
    return success("Endpoint deleted", {})


@router.post("/endpoints/{endpoint_id}/activate")
def admin_activate_endpoint(endpoint_id: int, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    return admin_update_endpoint(endpoint_id, EndpointUpdate(is_active=True), request, db, admin)


@router.post("/endpoints/{endpoint_id}/deactivate")
def admin_deactivate_endpoint(endpoint_id: int, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    return admin_update_endpoint(endpoint_id, EndpointUpdate(is_active=False), request, db, admin)


@router.get("/plans")
def admin_plans(db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    plans = db.query(Plan).order_by(Plan.sort_order).all()
    return success("Plans retrieved", [plan_public(plan) for plan in plans])


@router.patch("/plans/{plan_id}")
def admin_update_plan(plan_id: int, payload: PlanUpdate, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    csrf(request, db, admin)
    plan = db.query(Plan).filter(Plan.id == plan_id).first()
    if not plan:
        raise AppError("Plan not found", code=404, error_type="NOT_FOUND")
    data = payload.model_dump(exclude_unset=True)
    for key, value in data.items():
        setattr(plan, key, value)
    db.add(plan)
    log_admin(db, admin.id, "update_plan", "plan", plan.id, data, admin_ip(request))
    db.commit()
    db.refresh(plan)
    return success("Plan updated", plan_public(plan))


@router.get("/payments")
def admin_payments(db: Session = Depends(get_db), admin: User = Depends(require_admin), status: str | None = None, limit: int = Query(default=50, ge=1, le=200), offset: int = Query(default=0, ge=0)):
    query = db.query(Payment)
    if status:
        query = query.filter(Payment.status == status)
    payments = query.order_by(Payment.created_at.desc()).offset(offset).limit(limit).all()
    return success("Payments retrieved", [payment_public(payment) for payment in payments])


@router.get("/payments/{payment_id}/proofs")
def admin_payment_proofs(payment_id: int, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    proofs = db.query(PaymentProof).filter(PaymentProof.payment_id == payment_id).order_by(PaymentProof.created_at.desc()).all()
    return success("Payment proofs retrieved", [proof_public(proof) for proof in proofs])


@router.post("/payments/{payment_id}/approve")
def admin_approve_payment(payment_id: int, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    csrf(request, db, admin)
    payment = db.query(Payment).filter(Payment.id == payment_id).first()
    if not payment:
        raise AppError("Payment not found", code=404, error_type="NOT_FOUND")
    payment_service.approve_payment(db, payment, admin)
    log_admin(db, admin.id, "approve_payment", "payment", payment.id, {}, admin_ip(request))
    db.commit()
    db.refresh(payment)
    return success("Payment approved and subscription activated", payment_public(payment))


@router.post("/payments/{payment_id}/reject")
def admin_reject_payment(payment_id: int, payload: PaymentReject, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    csrf(request, db, admin)
    payment = db.query(Payment).filter(Payment.id == payment_id).first()
    if not payment:
        raise AppError("Payment not found", code=404, error_type="NOT_FOUND")
    payment_service.reject_payment(db, payment, admin, payload.reason)
    log_admin(db, admin.id, "reject_payment", "payment", payment.id, {"reason": payload.reason}, admin_ip(request))
    db.commit()
    db.refresh(payment)
    return success("Payment rejected", payment_public(payment))


@router.get("/redeem")
def admin_redeem(db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    codes = db.query(RedeemCode).order_by(RedeemCode.created_at.desc()).all()
    return success("Redeem codes retrieved", [redeem_public(code) for code in codes])


@router.post("/redeem")
def admin_create_redeem(payload: RedeemCreate, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    csrf(request, db, admin)
    code = payload.code.strip().upper() if payload.code else redeem_service.generate_unique_redeem_code(db)
    if db.query(RedeemCode.id).filter(RedeemCode.code == code).first():
        raise AppError("Redeem code already exists", code=409, error_type="CONFLICT")
    redeem = RedeemCode(
        code=code,
        discount_type=payload.discount_type,
        discount_value=payload.discount_value,
        applicable_plans=payload.applicable_plans,
        max_uses=payload.max_uses,
        per_user_limit=payload.per_user_limit,
        expires_at=datetime.fromisoformat(payload.expires_at.replace("Z", "+00:00")) if payload.expires_at else None,
        is_active=payload.is_active,
        created_by=admin.id,
    )
    db.add(redeem)
    db.flush()
    log_admin(db, admin.id, "create_redeem", "redeem_code", redeem.id, redeem_public(redeem), admin_ip(request))
    db.commit()
    db.refresh(redeem)
    return success("Redeem code created", redeem_public(redeem))


@router.post("/redeem/generate")
def admin_generate_redeem(payload: RedeemGenerate, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    csrf(request, db, admin)
    created = []
    for _ in range(payload.count):
        code = redeem_service.generate_unique_redeem_code(db)
        redeem = RedeemCode(
            code=code,
            discount_type=payload.discount_type,
            discount_value=payload.discount_value,
            applicable_plans=payload.applicable_plans,
            max_uses=payload.max_uses,
            per_user_limit=payload.per_user_limit,
            expires_at=datetime.fromisoformat(payload.expires_at.replace("Z", "+00:00")) if payload.expires_at else None,
            is_active=True,
            created_by=admin.id,
        )
        db.add(redeem)
        db.flush()
        created.append(redeem)
    log_admin(db, admin.id, "generate_redeem", "redeem_code", None, {"count": len(created)}, admin_ip(request))
    db.commit()
    return success("Redeem codes generated", [redeem_public(code) for code in created])


@router.patch("/redeem/{redeem_id}")
def admin_update_redeem(redeem_id: int, payload: RedeemUpdate, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    csrf(request, db, admin)
    redeem = db.query(RedeemCode).filter(RedeemCode.id == redeem_id).first()
    if not redeem:
        raise AppError("Redeem code not found", code=404, error_type="NOT_FOUND")
    data = payload.model_dump(exclude_unset=True)
    for key, value in data.items():
        if key == "expires_at" and value:
            value = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        setattr(redeem, key, value)
    db.add(redeem)
    log_admin(db, admin.id, "update_redeem", "redeem_code", redeem.id, data, admin_ip(request))
    db.commit()
    db.refresh(redeem)
    return success("Redeem code updated", redeem_public(redeem))


@router.delete("/redeem/{redeem_id}")
def admin_delete_redeem(redeem_id: int, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    csrf(request, db, admin)
    redeem = db.query(RedeemCode).filter(RedeemCode.id == redeem_id).first()
    if not redeem:
        raise AppError("Redeem code not found", code=404, error_type="NOT_FOUND")
    log_admin(db, admin.id, "delete_redeem", "redeem_code", redeem.id, {"code": redeem.code}, admin_ip(request))
    db.delete(redeem)
    db.commit()
    return success("Redeem code deleted", {})


@router.get("/redeem-history")
def admin_redeem_history(db: Session = Depends(get_db), admin: User = Depends(require_admin), limit: int = Query(default=100, ge=1, le=200)):
    history = db.query(RedeemHistory).order_by(RedeemHistory.created_at.desc()).limit(limit).all()
    return success("Redeem history retrieved", [{"id": h.id, "redeem_code_id": h.redeem_code_id, "user_id": h.user_id, "payment_id": h.payment_id, "discount_amount": str(h.discount_amount), "amount_before": str(h.amount_before), "amount_after": str(h.amount_after), "created_at": h.created_at.isoformat()} for h in history])


@router.get("/providers")
def admin_providers(db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    settings = get_settings()
    return success(
        "Provider status retrieved",
        {
            "download": download_provider_status(),
            "ai": {"active": ai_provider_configured()},
            "spotify": {"active": spotify_configured()},
            "object_storage": {"active": object_storage_configured()},
            "database": {"active": bool(settings.database_url)},
            "session": {"active": bool(settings.session_secret or settings.secret_key)},
        },
    )


@router.get("/settings")
def admin_settings(db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    settings = db.query(SystemSetting).order_by(SystemSetting.key).all()
    return success("Settings retrieved", [{"key": setting.key, "value": setting.value} for setting in settings])


@router.patch("/settings/{key}")
def admin_update_setting(key: str, payload: SystemSettingUpdate, request: Request, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    csrf(request, db, admin)
    setting = db.query(SystemSetting).filter(SystemSetting.key == key).first()
    if not setting:
        setting = SystemSetting(key=key, value=payload.value)
    else:
        setting.value = payload.value
    db.add(setting)
    log_admin(db, admin.id, "update_setting", "system_setting", key, {"value": payload.value}, admin_ip(request))
    db.commit()
    return success("Setting updated", {"key": key, "value": payload.value})


@router.get("/logs")
def admin_logs(db: Session = Depends(get_db), admin: User = Depends(require_admin), limit: int = Query(default=100, ge=1, le=200)):
    logs = db.query(AdminLog).order_by(AdminLog.created_at.desc()).limit(limit).all()
    return success("Admin logs retrieved", [{"id": log.id, "admin_user_id": log.admin_user_id, "action": log.action, "entity_type": log.entity_type, "entity_id": log.entity_id, "metadata": log.admin_metadata, "created_at": log.created_at.isoformat()} for log in logs])
