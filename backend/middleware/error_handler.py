from fastapi import Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend.utils.logger import logger

from backend.utils.response import AppError, error

ERROR_TYPE_BY_CODE = {
    400: "BAD_REQUEST",
    401: "AUTHENTICATION_ERROR",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    409: "CONFLICT",
    413: "PAYLOAD_TOO_LARGE",
    415: "UNSUPPORTED_MEDIA_TYPE",
    422: "VALIDATION_ERROR",
    429: "RATE_LIMIT_EXCEEDED",
    500: "INTERNAL_SERVER_ERROR",
    503: "SERVICE_UNAVAILABLE",
}


def error_response(status_code: int, message: str, error_type: str, data=None) -> JSONResponse:
    return JSONResponse(status_code=status_code, content=error(message, status_code, error_type, data=data))


async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    return error_response(exc.code, exc.message, exc.error_type, data=exc.data)


async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    return error_response(422, "Request validation failed", "VALIDATION_ERROR", data=jsonable_encoder(exc.errors()))


async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    message = exc.detail if isinstance(exc.detail, str) else "HTTP error"
    return error_response(exc.status_code, message, ERROR_TYPE_BY_CODE.get(exc.status_code, "HTTP_ERROR"))


async def database_error_handler(request: Request, exc: SQLAlchemyError) -> JSONResponse:
    return error_response(503, "Database error", "DATABASE_ERROR")


async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled request error", extra={"path": request.url.path, "method": request.method})
    return error_response(500, "Internal server error", "INTERNAL_SERVER_ERROR")
