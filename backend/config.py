from functools import lru_cache
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "AYAKA SYNC API"
    admin_display_name: str = "Ayaka Sync"
    owner_name: str = "OLPI STORE"
    creator_name: str = "ayakaapi"
    branding: str = "Powered by ayakaapi"
    base_url: str = ""
    debug: bool = False

    database_url: str = ""
    database_pool_size: int = 5
    database_max_overflow: int = 10
    database_pool_timeout: int = 30

    secret_key: str = ""
    session_secret: str = ""
    session_cookie_name: str = "ayaka_session"
    session_ttl_hours: int = 24 * 7
    session_cookie_secure: bool = True
    session_cookie_samesite: str = "lax"

    initial_admin_username: str = "OLPI STORE"
    initial_admin_password: str = ""
    initial_admin_email: str = "admin@example.com"

    cors_origins: List[str] = Field(default_factory=list)
    rate_limit_per_minute: int = 60
    max_upload_bytes: int = 5 * 1024 * 1024

    ai_api_key: str = ""
    ai_api_base_url: str = ""
    ai_default_model: str = ""

    object_storage_endpoint: str = ""
    object_storage_access_key: str = ""
    object_storage_secret_key: str = ""
    object_storage_bucket: str = ""
    object_storage_region: str = "auto"
    object_storage_public_base_url: str = ""

    whatsapp_channel: str = "https://whatsapp.com/channel/0029VbEbK4dHgZWWJmXFP52o"
    github_url: str = "https://github.com/pam873853-source"

    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    email_from: str = ""

    spotify_client_id: str = ""
    spotify_client_secret: str = ""
    spotify_redirect_uri: str = ""

    download_provider_base_url: str = ""
    download_provider_api_key: str = ""
    download_provider: str = "yt-dlp"
    tiktok_api_key: str = ""
    rapidapi_key: str = ""
    rapidapi_host: str = ""
    download_max_file_bytes: int = 100 * 1024 * 1024
    download_timeout_seconds: int = 60

    qr_code_path: str = "frontend/public/assets/ayaka-qr.png"

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value):
        if value is None or value == "":
            return []
        if isinstance(value, list):
            return value
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    @field_validator("session_cookie_samesite")
    @classmethod
    def validate_samesite(cls, value):
        if value.lower() not in {"lax", "strict", "none"}:
            raise ValueError("session_cookie_samesite must be lax, strict, or none")
        return value.lower()


@lru_cache
def get_settings() -> Settings:
    return Settings()
