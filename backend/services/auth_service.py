from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session as DbSession

from backend.config import get_settings
from backend.models import PasswordResetToken, Session, User
from backend.services.email_service import send_email
from backend.utils.security import (
    generate_csrf_token,
    generate_reset_token,
    generate_session_token,
    hash_password,
    hash_reset_token,
    hash_session_token,
    validate_password,
    validate_username,
    verify_password,
)
from backend.utils.validators import validate_email


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def user_public(user: User) -> dict:
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "display_name": user.display_name,
        "role": user.role,
        "is_active": user.is_active,
        "is_suspended": user.is_suspended,
        "must_change_password": user.must_change_password,
        "last_login_at": user.last_login_at.isoformat() if user.last_login_at else None,
        "created_at": user.created_at.isoformat(),
    }


def find_user_by_username_or_email(db: DbSession, username: str) -> User | None:
    normalized = username.strip().lower()
    return (
        db.query(User)
        .filter((User.username.ilike(normalized)) | (User.email.ilike(normalized)))
        .first()
    )


def register_user(db: DbSession, username: str, email: str, password: str, display_name: str | None) -> User:
    username = validate_username(username)
    email = validate_email(email)
    validate_password(password)
    if db.query(User.id).filter(User.username.ilike(username)).first():
        raise ValueError("Username is already taken")
    if db.query(User.id).filter(User.email.ilike(email)).first():
        raise ValueError("Email is already registered")
    user = User(
        username=username,
        email=email,
        display_name=display_name or username,
        password_hash=hash_password(password),
        role="user",
        is_active=True,
        is_suspended=False,
    )
    db.add(user)
    db.flush()
    free_plan = None
    from backend.models import Plan, Subscription

    free_plan = db.query(Plan).filter(Plan.code == "free", Plan.is_active == True).first()
    if free_plan:
        db.add(Subscription(user_id=user.id, plan_id=free_plan.id, status="ACTIVE", starts_at=utc_now(), ends_at=None))
    return user


def authenticate_user(db: DbSession, username: str, password: str) -> User:
    user = find_user_by_username_or_email(db, username)
    if not user or not verify_password(password, user.password_hash):
        raise ValueError("Invalid username or password")
    if not user.is_active:
        raise ValueError("Account is inactive")
    if user.is_suspended:
        raise ValueError("Account is suspended")
    user.last_login_at = utc_now()
    db.add(user)
    return user


def create_session(db: DbSession, user: User, ip_address: str | None, user_agent: str | None) -> tuple[str, str]:
    settings = get_settings()
    token = generate_session_token()
    csrf_token = generate_csrf_token()
    expires_at = utc_now() + timedelta(hours=settings.session_ttl_hours)
    session = Session(
        user_id=user.id,
        session_token_hash=hash_session_token(token),
        csrf_token=csrf_token,
        expires_at=expires_at,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    db.add(session)
    db.flush()
    return token, csrf_token


def get_session_by_token(db: DbSession, token: str) -> Session | None:
    if not token:
        return None
    session = db.query(Session).filter(Session.session_token_hash == hash_session_token(token)).first()
    if not session:
        return None
    if session.revoked_at is not None:
        return None
    expires = session.expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if expires <= utc_now():
        return None
    return session


def get_user_by_session(db: DbSession, token: str) -> User | None:
    session = get_session_by_token(db, token)
    if not session:
        return None
    user = db.query(User).filter(User.id == session.user_id).first()
    if not user or not user.is_active or user.is_suspended:
        return None
    return user


def revoke_session(db: DbSession, token: str) -> None:
    session = get_session_by_token(db, token)
    if session:
        session.revoked_at = utc_now()
        db.add(session)


def change_password(db: DbSession, user: User, current_password: str, new_password: str) -> None:
    if not verify_password(current_password, user.password_hash):
        raise ValueError("Current password is incorrect")
    validate_password(new_password)
    user.password_hash = hash_password(new_password)
    user.must_change_password = False
    db.add(user)
    db.query(Session).filter(Session.user_id == user.id, Session.revoked_at.is_(None)).update(
        {"revoked_at": utc_now()}
    )


def create_password_reset(db: DbSession, email: str, base_url: str) -> None:
    email = validate_email(email)
    user = db.query(User).filter(User.email.ilike(email)).first()
    if not user:
        return
    token = generate_reset_token()
    reset = PasswordResetToken(
        user_id=user.id,
        token_hash=hash_reset_token(token),
        expires_at=utc_now() + timedelta(minutes=30),
    )
    db.add(reset)
    reset_url = f"{base_url.rstrip('/')}/pages/reset-password.html?token={token}"
    send_email(user.email, "AYAKA SYNC API password reset", f"Reset your password: {reset_url}")


def reset_password(db: DbSession, token: str, new_password: str) -> None:
    validate_password(new_password)
    reset = db.query(PasswordResetToken).filter(PasswordResetToken.token_hash == hash_reset_token(token)).first()
    if not reset or reset.used_at is not None:
        raise ValueError("Invalid reset token")
    expires = reset.expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if expires <= utc_now():
        raise ValueError("Reset token is expired")
    user = db.query(User).filter(User.id == reset.user_id).first()
    if not user:
        raise ValueError("Invalid reset token")
    user.password_hash = hash_password(new_password)
    user.must_change_password = False
    reset.used_at = utc_now()
    db.add(user)
    db.add(reset)
    db.query(Session).filter(Session.user_id == user.id, Session.revoked_at.is_(None)).update(
        {"revoked_at": utc_now()}
    )
