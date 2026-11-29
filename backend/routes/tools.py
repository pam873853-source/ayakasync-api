import base64
import io
from datetime import datetime, timezone

import qrcode
from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from backend.config import get_settings
from backend.database import get_db
from backend.middleware.api_auth import require_api_key
from backend.models import APIEndpoint, ShortURL
from backend.schemas.downloader import Base64Request, ShortenerRequest
from backend.utils.response import AppError, success
from backend.utils.security import base64_decode, base64_encode, generate_short_code
from backend.utils.validators import validate_http_url

router = APIRouter(tags=["Tools"])


@router.get("/api/tools/ping")
def ping():
    return success("pong", {"message": "pong"})


@router.get("/api/tools/info")
def info(db: Session = Depends(get_db)):
    settings = get_settings()
    return success(
        "AYAKA SYNC API information",
        {
            "app_name": settings.app_name,
            "creator": settings.creator_name,
            "admin_display_name": settings.admin_display_name,
            "owner": settings.owner_name,
            "version": "1.0.0",
            "base_url": settings.base_url,
            "whatsapp_channel": settings.whatsapp_channel,
            "github_url": settings.github_url,
            "total_active_endpoints": db.query(APIEndpoint.id).filter(APIEndpoint.is_active == True).count(),
        },
    )


@router.post("/api/tools/shortener")
def shortener(payload: ShortenerRequest, request: Request, db: Session = Depends(get_db), key=Depends(require_api_key)):
    target_url = validate_http_url(payload.url)
    expires_at = None
    if payload.expires_at:
        expires_at = datetime.fromisoformat(payload.expires_at.replace("Z", "+00:00"))
    code = generate_short_code()
    while db.query(ShortURL.id).filter(ShortURL.code == code).first():
        code = generate_short_code()
    user = request.state.user
    record = ShortURL(user_id=user.id if user else None, code=code, target_url=target_url, expires_at=expires_at, is_active=True)
    db.add(record)
    db.commit()
    db.refresh(record)
    base_url = get_settings().base_url.rstrip("/")
    short_url = f"{base_url}/s/{code}" if base_url else f"/s/{code}"
    return success("Short URL created", {"code": code, "short_url": short_url, "target_url": target_url, "expires_at": expires_at.isoformat() if expires_at else None})


@router.get("/s/{code}")
def follow_short_url(code: str, db: Session = Depends(get_db)):
    record = db.query(ShortURL).filter(ShortURL.code == code, ShortURL.is_active == True).first()
    if not record:
        raise AppError("Short URL not found", code=404, error_type="NOT_FOUND")
    if record.expires_at is not None:
        expires = record.expires_at
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=timezone.utc)
        if expires <= datetime.now(timezone.utc):
            raise AppError("Short URL is expired", code=410, error_type="EXPIRED")
    record.click_count = int(record.click_count or 0) + 1
    db.add(record)
    db.commit()
    return RedirectResponse(record.target_url, status_code=302)


@router.get("/api/tools/qr")
def qr(data: str = Query(min_length=1, max_length=2000), size: int = Query(default=256, ge=64, le=1024), key=Depends(require_api_key)):
    image = qrcode.make(data, box_size=max(1, size // 32))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    payload = base64.b64encode(buffer.getvalue()).decode("ascii")
    return success("QR code generated", {"format": "png", "mime_type": "image/png", "image_base64": payload, "size": size})


@router.post("/api/tools/base64")
def base64_tool(payload: Base64Request, key=Depends(require_api_key)):
    if payload.action == "encode":
        result = base64_encode(payload.text)
    else:
        try:
            result = base64_decode(payload.text)
        except ValueError as exc:
            raise AppError("Invalid Base64 input", code=400, error_type="BAD_REQUEST") from exc
    return success("Base64 processed", {"action": payload.action, "result": result})
