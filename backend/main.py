import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.config import get_settings
from backend.database import init_db, session_scope
from backend.middleware.error_handler import (
    app_error_handler,
    database_error_handler,
    http_exception_handler,
    unhandled_error_handler,
    validation_error_handler,
    error_response,
)
from backend.middleware.rate_limit import RateLimiter, client_identifier
from backend.middleware.request_logging import log_request
from backend.models import User
from backend.routes.auth import login as login_alias, register as register_alias
from backend.routes import (
    account_router,
    admin_router,
    ai_router,
    api_keys_router,
    auth_router,
    docs_router,
    downloader_router,
    payments_router,
    plans_router,
    redeem_router,
    statistics_router,
    system_router,
    tools_router,
)
from backend.utils.response import AppError, success
from backend.utils.security import hash_password

from sqlalchemy.exc import SQLAlchemyError
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

settings = get_settings()
rate_limiter = RateLimiter(settings.rate_limit_per_minute)


def bootstrap_admin() -> None:
    if not settings.initial_admin_password:
        return
    with session_scope() as db:
        existing = db.query(User.id).filter(User.role.in_(["admin", "owner"])).first()
        if existing:
            return
        admin = User(
            username=settings.initial_admin_username,
            email=settings.initial_admin_email,
            display_name=settings.admin_display_name,
            password_hash=hash_password(settings.initial_admin_password),
            role="owner",
            is_active=True,
            is_suspended=False,
            must_change_password=True,
        )
        db.add(admin)


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.database_url:
        init_db()
        bootstrap_admin()
    yield


app = FastAPI(
    title="AYAKA SYNC API",
    version="1.0.0",
    description="AYAKA SYNC API FastAPI backend. Created by ayakaapi. Owner: OLPI STORE.",
    lifespan=lifespan,
    docs_url=None,
    openapi_url="/api/openapi.json",
    redoc_url="/api/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins or ["http://localhost:8000", "http://127.0.0.1:8000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_exception_handler(AppError, app_error_handler)
app.add_exception_handler(RequestValidationError, validation_error_handler)
app.add_exception_handler(StarletteHTTPException, http_exception_handler)
app.add_exception_handler(SQLAlchemyError, database_error_handler)
app.add_exception_handler(Exception, unhandled_error_handler)


@app.middleware("http")
async def request_middleware(request: Request, call_next):
    started = time.perf_counter()
    try:
        if not request.url.path.startswith("/api/auth/login") and not request.url.path.startswith("/api/auth/register"):
            rate_limiter.check(client_identifier(request), settings.rate_limit_per_minute)
        response = await call_next(request)
    except AppError as exc:
        response = error_response(exc.code, exc.message, exc.error_type, data=exc.data)
    await log_request(request, response, started)
    return response


app.include_router(auth_router)
app.add_api_route("/api/register", register_alias, methods=["POST"], name="api-register-alias")
app.add_api_route("/api/login", login_alias, methods=["POST"], name="api-login-alias")
app.include_router(account_router)
app.include_router(api_keys_router)
app.include_router(plans_router)
app.include_router(payments_router)
app.include_router(redeem_router)
app.include_router(statistics_router)
app.include_router(docs_router)
app.include_router(ai_router)
app.include_router(tools_router)
app.include_router(downloader_router)
app.include_router(system_router)
app.include_router(admin_router)


@app.get("/api/meta")
def meta():
    return success(
        "AYAKA SYNC API",
        {
            "app_name": settings.app_name,
            "creator": settings.creator_name,
            "admin_display_name": settings.admin_display_name,
            "owner": settings.owner_name,
            "base_url": settings.base_url,
            "whatsapp_channel": settings.whatsapp_channel,
            "github_url": settings.github_url,
        },
    )


frontend_dir = Path(__file__).resolve().parents[1] / "frontend"
if frontend_dir.exists():
    app.mount("/", StaticFiles(directory=str(frontend_dir), html=True), name="frontend")
