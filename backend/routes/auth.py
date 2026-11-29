from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.config import get_settings
from backend.database import get_db
from backend.middleware.api_auth import current_session, current_user, verify_csrf
from backend.models import Session as SessionModel
from backend.models import User
from backend.schemas.auth import LoginRequest, PasswordChangeRequest, PasswordResetConfirm, PasswordResetRequest, RegisterRequest
from backend.services import auth_service
from backend.utils.response import AppError, success
from backend.utils.validators import validate_password

router = APIRouter(prefix="/api/auth", tags=["Auth"])


def set_session_cookie(response: Response, token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        key=settings.session_cookie_name,
        value=token,
        max_age=settings.session_ttl_hours * 3600,
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite=settings.session_cookie_samesite,
        path="/",
    )


@router.post("/register")
def register(payload: RegisterRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    try:
        user = auth_service.register_user(db, payload.username, payload.email, payload.password, payload.display_name)
        token, csrf_token = auth_service.create_session(db, user, request.client.host if request.client else None, request.headers.get("user-agent"))
        db.commit()
        db.refresh(user)
    except ValueError as exc:
        db.rollback()
        raise AppError(str(exc), code=400, error_type="BAD_REQUEST") from exc
    except IntegrityError as exc:
        db.rollback()
        raise AppError("user sudah ada", code=400, error_type="USER_ALREADY_EXISTS") from exc
    except RuntimeError as exc:
        db.rollback()
        raise AppError(str(exc), code=503, error_type="SESSION_SECRET_NOT_CONFIGURED") from exc
    set_session_cookie(response, token)
    return success("Registration successful", {"user": auth_service.user_public(user), "csrf_token": csrf_token})


@router.post("/login")
def login(payload: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    try:
        user = auth_service.authenticate_user(db, payload.username, payload.password)
        token, csrf_token = auth_service.create_session(db, user, request.client.host if request.client else None, request.headers.get("user-agent"))
        db.commit()
        db.refresh(user)
    except ValueError as exc:
        db.rollback()
        raise AppError(str(exc), code=401, error_type="AUTHENTICATION_ERROR") from exc
    except RuntimeError as exc:
        db.rollback()
        raise AppError(str(exc), code=503, error_type="SESSION_SECRET_NOT_CONFIGURED") from exc
    set_session_cookie(response, token)
    return success("Login successful", {"user": auth_service.user_public(user), "csrf_token": csrf_token, "must_change_password": user.must_change_password})


@router.post("/logout")
def logout(request: Request, response: Response, db: Session = Depends(get_db), user: User = Depends(current_user)):
    session = current_session(request, db)
    verify_csrf(request, session)
    token = request.cookies.get(get_settings().session_cookie_name, "")
    auth_service.revoke_session(db, token)
    db.commit()
    response.delete_cookie(get_settings().session_cookie_name, path="/")
    return success("Logout successful", {})


@router.get("/me")
def me(request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    session = current_session(request, db)
    return success("Current user", {"user": auth_service.user_public(user), "csrf_token": session.csrf_token if session else None})


@router.get("/csrf")
def csrf(request: Request, db: Session = Depends(get_db), session: SessionModel | None = Depends(current_session)):
    return success("CSRF token", {"csrf_token": session.csrf_token if session else None})


@router.post("/change-password")
def change_password(payload: PasswordChangeRequest, request: Request, db: Session = Depends(get_db), user: User = Depends(current_user)):
    session = current_session(request, db)
    verify_csrf(request, session)
    try:
        validate_password(payload.new_password)
        auth_service.change_password(db, user, payload.current_password, payload.new_password)
        db.commit()
    except ValueError as exc:
        db.rollback()
        raise AppError(str(exc), code=400, error_type="BAD_REQUEST") from exc
    return success("Password changed", {})


@router.post("/forgot-password")
def forgot_password(payload: PasswordResetRequest, db: Session = Depends(get_db)):
    settings = get_settings()
    try:
        auth_service.create_password_reset(db, payload.email, settings.base_url)
        db.commit()
    except AppError:
        db.rollback()
        raise
    return success("If the email exists, a reset link has been sent", {})


@router.post("/reset-password")
def reset_password(payload: PasswordResetConfirm, db: Session = Depends(get_db)):
    try:
        auth_service.reset_password(db, payload.token, payload.new_password)
        db.commit()
    except ValueError as exc:
        db.rollback()
        raise AppError(str(exc), code=400, error_type="BAD_REQUEST") from exc
    return success("Password reset successful", {})
