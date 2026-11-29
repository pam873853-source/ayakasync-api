from datetime import datetime, timedelta, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.models import APIEndpoint, APIKey, APIRequest, DownloaderJob, Payment, RedeemCode, Subscription, User

PAID_STATUS = "APPROVED"
PENDING_STATUS = "WAITING_VERIFICATION"


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def start_of_day() -> datetime:
    now = utc_now()
    return now.replace(hour=0, minute=0, second=0, microsecond=0)


def scalar(db: Session, query) -> int:
    return int(query.scalar() or 0)


def overview(db: Session) -> dict:
    total_requests = scalar(db, db.query(func.count(APIRequest.id)))
    requests_today = scalar(db, db.query(func.count(APIRequest.id)).filter(APIRequest.request_at >= start_of_day()))
    total_users = scalar(db, db.query(func.count(User.id)))
    total_api_keys = scalar(db, db.query(func.count(APIKey.id)))
    total_endpoints = scalar(db, db.query(func.count(APIEndpoint.id)).filter(APIEndpoint.is_active == True))
    total_downloads = scalar(db, db.query(func.count(DownloaderJob.id)).filter(DownloaderJob.status == "COMPLETED"))
    successful_requests = scalar(db, db.query(func.count(APIRequest.id)).filter(APIRequest.success == True))
    failed_requests = scalar(db, db.query(func.count(APIRequest.id)).filter(APIRequest.success == False))
    active_users = scalar(
        db,
        db.query(func.count(func.distinct(APIRequest.user_id))).filter(APIRequest.request_at >= utc_now() - timedelta(hours=24)),
    )
    total_payments = scalar(db, db.query(func.count(Payment.id)))
    pending_payments = scalar(db, db.query(func.count(Payment.id)).filter(Payment.status == PENDING_STATUS))
    approved_payments = scalar(db, db.query(func.count(Payment.id)).filter(Payment.status == PAID_STATUS))
    revenue = db.query(func.coalesce(func.sum(Payment.amount), 0)).filter(Payment.status == PAID_STATUS).scalar()
    active_subscriptions = scalar(db, db.query(func.count(Subscription.id)).filter(Subscription.status == "ACTIVE"))
    total_redeem_codes = scalar(db, db.query(func.count(RedeemCode.id)))
    return {
        "total_requests": total_requests,
        "requests_today": requests_today,
        "total_users": total_users,
        "total_api_keys": total_api_keys,
        "total_endpoints": total_endpoints,
        "total_downloads": total_downloads,
        "successful_requests": successful_requests,
        "failed_requests": failed_requests,
        "active_users": active_users,
        "total_payments": total_payments,
        "pending_payments": pending_payments,
        "approved_payments": approved_payments,
        "total_revenue": str(revenue or 0),
        "active_subscriptions": active_subscriptions,
        "total_redeem_codes": total_redeem_codes,
    }


def requests_per_hour(db: Session, hours: int = 24) -> list[dict]:
    since = utc_now() - timedelta(hours=hours)
    rows = (
        db.query(func.date_trunc("hour", APIRequest.request_at).label("bucket"), func.count(APIRequest.id).label("count"))
        .filter(APIRequest.request_at >= since)
        .group_by(func.date_trunc("hour", APIRequest.request_at))
        .order_by(func.date_trunc("hour", APIRequest.request_at))
        .all()
    )
    return [{"bucket": bucket.isoformat() if bucket else None, "count": int(count)} for bucket, count in rows]


def requests_per_day(db: Session, days: int = 30) -> list[dict]:
    since = utc_now() - timedelta(days=days)
    rows = (
        db.query(func.date_trunc("day", APIRequest.request_at).label("bucket"), func.count(APIRequest.id).label("count"))
        .filter(APIRequest.request_at >= since)
        .group_by(func.date_trunc("day", APIRequest.request_at))
        .order_by(func.date_trunc("day", APIRequest.request_at))
        .all()
    )
    return [{"bucket": bucket.isoformat() if bucket else None, "count": int(count)} for bucket, count in rows]


def endpoint_usage(db: Session, limit: int = 20) -> list[dict]:
    rows = (
        db.query(APIEndpoint.path, APIEndpoint.method, func.count(APIRequest.id).label("count"))
        .join(APIRequest, APIRequest.endpoint_id == APIEndpoint.id)
        .group_by(APIEndpoint.id, APIEndpoint.path, APIEndpoint.method)
        .order_by(func.count(APIRequest.id).desc())
        .limit(limit)
        .all()
    )
    return [{"path": path, "method": method, "count": int(count)} for path, method, count in rows]


def api_key_usage(db: Session, limit: int = 20) -> list[dict]:
    rows = (
        db.query(APIKey.id, APIKey.name, APIKey.key_prefix, APIKey.request_count)
        .order_by(APIKey.request_count.desc())
        .limit(limit)
        .all()
    )
    return [{"id": id_, "name": name, "key_prefix": prefix, "request_count": int(count or 0)} for id_, name, prefix, count in rows]


def active_users_series(db: Session, days: int = 30) -> list[dict]:
    since = utc_now() - timedelta(days=days)
    rows = (
        db.query(func.date_trunc("day", APIRequest.request_at).label("bucket"), func.count(func.distinct(APIRequest.user_id)).label("count"))
        .filter(APIRequest.request_at >= since)
        .group_by(func.date_trunc("day", APIRequest.request_at))
        .order_by(func.date_trunc("day", APIRequest.request_at))
        .all()
    )
    return [{"bucket": bucket.isoformat() if bucket else None, "count": int(count)} for bucket, count in rows]
