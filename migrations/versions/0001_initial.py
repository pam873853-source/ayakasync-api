from collections.abc import Sequence
from pathlib import Path

from alembic import op

revision: str = "0001_initial"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SCHEMA_PATH = Path(__file__).resolve().parents[2] / "database" / "schema.sql"
TABLES = [
    "short_urls",
    "downloader_jobs",
    "system_settings",
    "admin_logs",
    "redeem_history",
    "redeem_codes",
    "payment_proofs",
    "payments",
    "request_logs",
    "api_requests",
    "api_endpoints",
    "subscriptions",
    "plans",
    "api_keys",
    "password_reset_tokens",
    "sessions",
    "users",
]


def upgrade() -> None:
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    op.execute(schema_sql)


def downgrade() -> None:
    for table in TABLES:
        op.execute(f'DROP TABLE IF EXISTS "{table}" CASCADE')
    op.execute("DROP FUNCTION IF EXISTS set_updated_at() CASCADE")
