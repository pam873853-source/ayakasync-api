from pathlib import Path

from sqlalchemy import create_engine

from backend.config import get_settings
from backend.database import normalize_database_url


def main() -> None:
    settings = get_settings()
    if not settings.database_url:
        raise RuntimeError("DATABASE_URL is not configured")
    schema_path = Path(__file__).resolve().parents[1] / "database" / "schema.sql"
    schema = schema_path.read_text(encoding="utf-8")
    url = normalize_database_url(settings.database_url)
    connect_args = {"sslmode": "require"} if url.startswith("postgresql") else {}
    engine = create_engine(url, connect_args=connect_args)
    with engine.begin() as connection:
        connection.exec_driver_sql(schema)
    print("AYAKA SYNC API database schema initialized")


if __name__ == "__main__":
    main()
