from sqlalchemy import text
from sqlalchemy.orm import Session

from fastapi import APIRouter, Depends

from backend.config import get_settings
from backend.database import get_db, is_database_configured
from backend.models import SystemSetting
from backend.services.ai_service import ai_provider_configured
from backend.services.downloader_service import download_provider_configured, download_provider_status
from backend.services.object_storage import object_storage_configured
from backend.services.spotify_service import spotify_configured
from backend.utils.response import success

router = APIRouter(tags=["System"])


@router.get("/api/system/status")
def system_status(db: Session = Depends(get_db)):
    settings = get_settings()
    database_connected = False
    maintenance_mode = False
    api_status = "operational"
    if is_database_configured():
        try:
            db.execute(text("SELECT 1"))
            database_connected = True
            setting = db.query(SystemSetting).filter(SystemSetting.key == "maintenance_mode").first()
            if setting:
                maintenance_mode = bool(setting.value)
            status_setting = db.query(SystemSetting).filter(SystemSetting.key == "api_status").first()
            if status_setting:
                api_status = str(status_setting.value).strip('"')
        except Exception:
            database_connected = False
            api_status = "degraded"
    return success(
        "System status retrieved",
        {
            "app_name": settings.app_name,
            "api_status": api_status,
            "database": {"configured": is_database_configured(), "connected": database_connected, "provider": "Neon PostgreSQL"},
            "maintenance_mode": maintenance_mode,
            "providers": {
                "ai": ai_provider_configured(),
                "download_provider": download_provider_status(),
                "spotify": spotify_configured(),
                "object_storage": object_storage_configured(),
            },
            "security": {
                "secret_key_configured": bool(settings.secret_key),
                "session_secret_configured": bool(settings.session_secret or settings.secret_key),
                "password_hashing": "bcrypt",
            },
            "base_url": settings.base_url,
            "creator": settings.creator_name,
            "owner": settings.owner_name,
            "admin_display_name": settings.admin_display_name,
            "whatsapp_channel": settings.whatsapp_channel,
            "github_url": settings.github_url,
        },
    )


@router.get("/api/health")
def health():
    return success("OK", {"status": "ok"})
