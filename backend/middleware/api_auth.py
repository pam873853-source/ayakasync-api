from fastapi import Depends, Request
from sqlalchemy.orm import Session

from backend.config import get_settings
from backend.database import get_db
from backend.models import Session as SessionModel
from backend.models import User
from backend.services.api_key_service import mark_api_key_used, validate_api_key
from backend.services.auth_service import get_session_by_token, get_user_by_session
from backend.utils.response import AppError
from backend.utils.security import constant_time_compare

ADMIN_ROLES = {"admin", "owner"}
OWNER_ROLES = {"owner"}


def session_token_from_request(request: Request) -> str:
    return request.cookies.get(get_settings().session_cookie_name, "")


def current_session(request: Request, db: Session = Depends(get_db)) -> SessionModel | None:
    return get_session_by_token(db, session_token_from_request(request))


def current_user(request: Request, db: Session = Depends(get_db)) -> User:
    user = get_user_by_session(db, session_token_from_request(request))
    if not user:
        raise AppError("Authentication required", code=401, error_type="AUTHENTICATION_ERROR")
    return user


def current_user_optional(request: Request, db: Session = Depends(get_db)) -> User | None:
    return get_user_by_session(db, session_token_from_request(request))


def require_admin(user: User = Depends(current_user)) -> User:
    if user.role not in ADMIN_ROLES:
        raise AppError("Administrator access required", code=403, error_type="FORBIDDEN")
    return user


def require_owner(user: User = Depends(current_user)) -> User:
    if user.role not in OWNER_ROLES:
        raise AppError("Owner access required", code=403, error_type="FORBIDDEN")
    return user


def require_api_key(request: Request, db: Session = Depends(get_db)):
    raw_key = request.headers.get("X-API-Key", "").strip()
    if not raw_key:
        raise AppError("Missing X-API-Key header", code=401, error_type="AUTHENTICATION_ERROR")
    key = validate_api_key(db, raw_key)
    if not key:
        raise AppError("Invalid API Key", code=401, error_type="AUTHENTICATION_ERROR")
    from backend.services.api_key_service import active_plan_for_user

    plan = active_plan_for_user(db, key.user_id)
    if plan and plan.request_limit is not None and int(key.request_count or 0) >= plan.request_limit:
        raise AppError("Plan request limit exceeded", code=429, error_type="PLAN_LIMIT_EXCEEDED")
    mark_api_key_used(db, key)
    request.state.api_key = key
    user = db.query(User).filter(User.id == key.user_id).first()
    if not user or not user.is_active or user.is_suspended:
        raise AppError("Account is inactive or suspended", code=403, error_type="FORBIDDEN")
    request.state.user = user
    db.commit()
    return key


def api_key_user(request: Request, db: Session = Depends(get_db)) -> User:
    key = request.state.api_key
    user = db.query(User).filter(User.id == key.user_id).first()
    if not user:
        raise AppError("User not found", code=401, error_type="AUTHENTICATION_ERROR")
    return user


def verify_csrf(request: Request, session: SessionModel | None) -> None:
    if session is None:
        return
    provided = request.headers.get("X-CSRF-Token", "")
    if not provided or not constant_time_compare(provided, session.csrf_token):
        raise AppError("CSRF token validation failed", code=403, error_type="CSRF_ERROR")
