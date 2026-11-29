from backend.routes.admin import router as admin_router
from backend.routes.account import router as account_router
from backend.routes.ai import router as ai_router
from backend.routes.api_keys import router as api_keys_router
from backend.routes.auth import router as auth_router
from backend.routes.docs import router as docs_router
from backend.routes.downloader import router as downloader_router
from backend.routes.payments import router as payments_router
from backend.routes.plans import router as plans_router
from backend.routes.redeem import router as redeem_router
from backend.routes.statistics import router as statistics_router
from backend.routes.system import router as system_router
from backend.routes.tools import router as tools_router

__all__ = [
    "admin_router",
    "account_router",
    "ai_router",
    "api_keys_router",
    "auth_router",
    "docs_router",
    "downloader_router",
    "payments_router",
    "plans_router",
    "redeem_router",
    "statistics_router",
    "system_router",
    "tools_router",
]
