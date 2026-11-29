from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class ContactInfo(BaseModel):
    whatsapp_channel: str


class ResponseMeta(BaseModel):
    response_time: str
    timestamp: str


class APIResponse(BaseModel):
    status: bool
    creator: str
    message: str
    data: Any = None
    meta: Optional[ResponseMeta] = None
    contact: ContactInfo
    powered_by: str
    branding: str
    app_name: Optional[str] = None
    error: Optional[Dict[str, Any]] = None


class ErrorDetail(BaseModel):
    code: int
    type: str
