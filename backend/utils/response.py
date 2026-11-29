from datetime import datetime, timezone
from time import perf_counter
from typing import Any

from backend.config import get_settings

settings = get_settings()


def iso_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def format_duration(start: float) -> str:
    ms = int((perf_counter() - start) * 1000)
    return f"{ms}ms"


def success(message: str, data: Any = None, start: float | None = None, extra_meta: dict | None = None) -> dict:
    s = get_settings()
    meta = {
        "response_time": format_duration(start) if start is not None else "0ms",
        "timestamp": iso_now(),
    }
    if extra_meta:
        meta.update(extra_meta)
    return {
        "status": True,
        "creator": s.creator_name,
        "message": message,
        "data": data if data is not None else {},
        "meta": meta,
        "contact": {"whatsapp_channel": s.whatsapp_channel},
        "powered_by": s.app_name,
        "branding": s.branding,
        "app_name": s.app_name,
    }


def error(message: str, code: int, error_type: str, start: float | None = None, data: Any = None) -> dict:
    s = get_settings()
    return {
        "status": False,
        "creator": s.creator_name,
        "message": message,
        "data": data,
        "error": {"code": code, "type": error_type},
        "contact": {"whatsapp_channel": s.whatsapp_channel},
        "powered_by": s.app_name,
        "branding": s.branding,
        "app_name": s.app_name,
        "meta": {"response_time": format_duration(start) if start is not None else "0ms", "timestamp": iso_now()},
    }


class AppError(Exception):
    def __init__(self, message: str, code: int = 400, error_type: str = "BAD_REQUEST", data: Any = None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.error_type = error_type
        self.data = data
