from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.middleware.api_auth import require_admin
from backend.models import User
from backend.services import statistics_service
from backend.utils.response import success

router = APIRouter(prefix="/api/statistics", tags=["Statistics"])


@router.get("/public")
def public_statistics(db: Session = Depends(get_db)):
    full = statistics_service.overview(db)
    return success(
        "Public statistics retrieved",
        {
            "total_requests": full["total_requests"],
            "requests_today": full["requests_today"],
            "total_users": full["total_users"],
            "total_api_keys": full["total_api_keys"],
            "total_endpoints": full["total_endpoints"],
            "total_downloads": full["total_downloads"],
            "active_users": full["active_users"],
            "successful_requests": full["successful_requests"],
            "failed_requests": full["failed_requests"],
        },
    )


@router.get("/overview")
def statistics_overview(db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    return success("Statistics retrieved", statistics_service.overview(db))


@router.get("/series")
def statistics_series(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
    hours: int = 24,
    days: int = 30,
):
    return success(
        "Statistics series retrieved",
        {
            "requests_per_hour": statistics_service.requests_per_hour(db, hours=hours),
            "requests_per_day": statistics_service.requests_per_day(db, days=days),
            "endpoint_usage": statistics_service.endpoint_usage(db),
            "api_key_usage": statistics_service.api_key_usage(db),
            "active_users": statistics_service.active_users_series(db, days=days),
        },
    )


@router.get("/endpoints")
def endpoint_usage(db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    return success("Endpoint usage retrieved", statistics_service.endpoint_usage(db))


@router.get("/api-keys")
def api_key_usage(db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    return success("API key usage retrieved", statistics_service.api_key_usage(db))


@router.get("/active-users")
def active_users(db: Session = Depends(get_db), admin: User = Depends(require_admin), days: int = 30):
    return success("Active users retrieved", statistics_service.active_users_series(db, days=days))
