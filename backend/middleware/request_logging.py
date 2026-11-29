import time

from sqlalchemy.orm import Session

from backend.database import SessionLocal, get_engine, is_database_configured
from backend.models import APIRequest, RequestLog
from backend.services.endpoint_service import find_endpoint_by_path
from backend.utils.security import sanitize_headers

EXCLUDED_PATHS = {"/api/health"}


async def log_request(request, response, start: float) -> None:
    if not is_database_configured():
        return
    if request.url.path in EXCLUDED_PATHS:
        return
    try:
        if SessionLocal is None:
            get_engine()
        assert SessionLocal is not None
        db: Session = SessionLocal()
        try:
            endpoint = find_endpoint_by_path(db, request.method, request.url.path)
            user_id = getattr(request.state, "user", None).id if getattr(request.state, "user", None) else None
            api_key_id = getattr(request.state, "api_key", None).id if getattr(request.state, "api_key", None) else None
            status_code = response.status_code
            success = status_code < 400
            response_time_ms = int((time.perf_counter() - start) * 1000)
            api_request = APIRequest(
                user_id=user_id,
                api_key_id=api_key_id,
                endpoint_id=endpoint.id if endpoint else None,
                method=request.method,
                path=request.url.path,
                status_code=status_code,
                success=success,
                response_time_ms=response_time_ms,
            )
            db.add(api_request)
            db.flush()
            db.add(
                RequestLog(
                    api_request_id=api_request.id,
                    user_id=user_id,
                    api_key_id=api_key_id,
                    endpoint_id=endpoint.id if endpoint else None,
                    method=request.method,
                    path=request.url.path,
                    query_params=dict(request.query_params),
                    request_headers=sanitize_headers(dict(request.headers)),
                    request_body=None,
                    ip_address=request.client.host if request.client else None,
                    user_agent=request.headers.get("user-agent"),
                    status_code=status_code,
                    error_code=None if success else "HTTP_ERROR",
                    error_message=None,
                )
            )
            db.commit()
        except Exception:
            db.rollback()
        finally:
            db.close()
    except Exception:
        return
