from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.middleware.api_auth import api_key_user, require_api_key
from backend.models import APIKey, APIRequest, Plan, Subscription, User
from backend.services.api_key_service import active_plan_for_user
from backend.utils.response import success

router = APIRouter(prefix="/api/account", tags=["Account"])


@router.get("/profile")
def profile(key=Depends(require_api_key), user: User = Depends(api_key_user), db: Session = Depends(get_db)):
    plan = active_plan_for_user(db, user.id)
    total_requests = db.query(func.count(APIRequest.id)).filter(APIRequest.user_id == user.id).scalar() or 0
    total_keys = db.query(func.count(APIKey.id)).filter(APIKey.user_id == user.id, APIKey.is_active == True, APIKey.revoked_at.is_(None)).scalar() or 0
    sub = db.query(Subscription).filter(Subscription.user_id == user.id, Subscription.status == "ACTIVE").first()
    return success(
        "Profile retrieved",
        {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "display_name": user.display_name,
            "avatar": user.avatar_url,
            "role": user.role,
            "active_plan": plan.name if plan else None,
            "active_plan_code": plan.code if plan else None,
            "joined_at": user.created_at.isoformat(),
            "plan_starts_at": sub.starts_at.isoformat() if sub else None,
            "plan_ends_at": sub.ends_at.isoformat() if sub and sub.ends_at else None,
            "total_api_requests": int(total_requests),
            "total_api_keys": int(total_keys),
        },
    )


@router.get("/usage")
def usage(key=Depends(require_api_key), user: User = Depends(api_key_user), db: Session = Depends(get_db)):
    key_id = key.id
    key_requests = int(key.request_count or 0)
    total_requests = db.query(func.count(APIRequest.id)).filter(APIRequest.user_id == user.id).scalar() or 0
    last_request = (
        db.query(APIRequest)
        .filter(APIRequest.api_key_id == key_id)
        .order_by(APIRequest.request_at.desc())
        .first()
    )
    plan = active_plan_for_user(db, user.id)
    return success(
        "Usage retrieved",
        {
            "api_key_id": key_id,
            "key_prefix": key.key_prefix,
            "request_count": key_requests,
            "max_requests": key.max_requests,
            "plan_request_limit": plan.request_limit if plan else None,
            "total_user_requests": int(total_requests),
            "last_request_at": last_request.request_at.isoformat() if last_request else None,
            "last_used_at": key.last_used_at.isoformat() if key.last_used_at else None,
        },
    )


@router.get("/history")
def history(
    key=Depends(require_api_key),
    user: User = Depends(api_key_user),
    db: Session = Depends(get_db),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    plan = active_plan_for_user(db, user.id)
    if plan and plan.history_limit is not None:
        limit = min(limit, plan.history_limit)
    rows = (
        db.query(APIRequest)
        .filter(APIRequest.user_id == user.id)
        .order_by(APIRequest.request_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    data = [
        {
            "id": row.id,
            "method": row.method,
            "path": row.path,
            "status_code": row.status_code,
            "success": row.success,
            "response_time_ms": row.response_time_ms,
            "request_at": row.request_at.isoformat(),
            "api_key_id": row.api_key_id,
            "endpoint_id": row.endpoint_id,
        }
        for row in rows
    ]
    return success("Request history retrieved", data, extra_meta={"limit": limit, "offset": offset})
