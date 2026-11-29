from datetime import datetime, timezone

from sqlalchemy.orm import Session

from backend.models import APIKey, Plan, Subscription, User
from backend.utils.security import api_key_prefix, generate_api_key, hash_api_key


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def key_public(key: APIKey) -> dict:
    return {
        "id": key.id,
        "name": key.name,
        "key_prefix": key.key_prefix,
        "last4": key.last4,
        "is_active": key.is_active,
        "revoked_at": key.revoked_at.isoformat() if key.revoked_at else None,
        "expires_at": key.expires_at.isoformat() if key.expires_at else None,
        "last_used_at": key.last_used_at.isoformat() if key.last_used_at else None,
        "request_count": int(key.request_count or 0),
        "max_requests": key.max_requests,
        "created_at": key.created_at.isoformat(),
    }


def active_plan_for_user(db: Session, user_id: int) -> Plan | None:
    sub = (
        db.query(Subscription)
        .filter(Subscription.user_id == user_id, Subscription.status == "ACTIVE")
        .order_by(Subscription.starts_at.desc())
        .first()
    )
    if not sub:
        plan = db.query(Plan).filter(Plan.code == "free").first()
        return plan
    if sub.ends_at is not None:
        ends = sub.ends_at
        if ends.tzinfo is None:
            ends = ends.replace(tzinfo=timezone.utc)
        if ends <= utc_now():
            plan = db.query(Plan).filter(Plan.code == "free").first()
            return plan
    return db.query(Plan).filter(Plan.id == sub.plan_id).first()


def max_api_keys_for_user(db: Session, user_id: int) -> int | None:
    plan = active_plan_for_user(db, user_id)
    return plan.max_api_keys if plan else None


def create_api_key(db: Session, user: User, name: str) -> tuple[APIKey, str]:
    name = name.strip()
    if not name:
        raise ValueError("API key name is required")
    max_keys = max_api_keys_for_user(db, user.id)
    if max_keys is not None:
        current = db.query(APIKey.id).filter(APIKey.user_id == user.id, APIKey.is_active == True, APIKey.revoked_at.is_(None)).count()
        if current >= max_keys:
            raise ValueError("API key limit reached for current plan")
    raw_key = generate_api_key()
    key = APIKey(
        user_id=user.id,
        name=name,
        key_prefix=api_key_prefix(raw_key),
        key_hash=hash_api_key(raw_key),
        last4=raw_key[-4:],
        is_active=True,
    )
    db.add(key)
    db.flush()
    return key, raw_key


def list_api_keys(db: Session, user_id: int) -> list[APIKey]:
    return db.query(APIKey).filter(APIKey.user_id == user_id).order_by(APIKey.created_at.desc()).all()


def get_api_key(db: Session, user_id: int, key_id: int) -> APIKey | None:
    return db.query(APIKey).filter(APIKey.id == key_id, APIKey.user_id == user_id).first()


def rename_api_key(db: Session, user_id: int, key_id: int, name: str) -> APIKey:
    key = get_api_key(db, user_id, key_id)
    if not key:
        raise ValueError("API key not found")
    name = name.strip()
    if not name:
        raise ValueError("API key name is required")
    key.name = name
    db.add(key)
    return key


def revoke_api_key(db: Session, user_id: int, key_id: int) -> APIKey:
    key = get_api_key(db, user_id, key_id)
    if not key:
        raise ValueError("API key not found")
    key.is_active = False
    key.revoked_at = utc_now()
    db.add(key)
    return key


def delete_api_key(db: Session, user_id: int, key_id: int) -> None:
    key = get_api_key(db, user_id, key_id)
    if not key:
        raise ValueError("API key not found")
    db.delete(key)


def regenerate_api_key(db: Session, user_id: int, key_id: int) -> tuple[APIKey, str]:
    key = get_api_key(db, user_id, key_id)
    if not key:
        raise ValueError("API key not found")
    raw_key = generate_api_key()
    key.key_prefix = api_key_prefix(raw_key)
    key.key_hash = hash_api_key(raw_key)
    key.last4 = raw_key[-4:]
    key.is_active = True
    key.revoked_at = None
    key.last_used_at = None
    key.request_count = 0
    db.add(key)
    db.flush()
    return key, raw_key


def validate_api_key(db: Session, raw_key: str) -> APIKey | None:
    if not raw_key or not raw_key.startswith("ayaka_"):
        return None
    key = db.query(APIKey).filter(APIKey.key_hash == hash_api_key(raw_key)).first()
    if not key or not key.is_active or key.revoked_at is not None:
        return None
    if key.expires_at is not None:
        expires = key.expires_at
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=timezone.utc)
        if expires <= utc_now():
            return None
    if key.max_requests is not None and int(key.request_count or 0) >= key.max_requests:
        return None
    return key


def mark_api_key_used(db: Session, key: APIKey) -> None:
    key.last_used_at = utc_now()
    key.request_count = int(key.request_count or 0) + 1
    db.add(key)
