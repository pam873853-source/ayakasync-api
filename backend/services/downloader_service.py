import asyncio

import httpx

from backend.config import get_settings
from backend.utils.logger import logger
from backend.utils.response import AppError

DOWNLOAD_USER_MESSAGE = "Layanan download sedang dalam perawatan, coba lagi"
DOWNLOAD_PROVIDER_ENV_VARS = [
    "DOWNLOAD_PROVIDER",
    "DOWNLOAD_PROVIDER_BASE_URL",
    "DOWNLOAD_PROVIDER_API_KEY",
    "TIKTOK_API_KEY",
    "RAPIDAPI_KEY",
    "RAPIDAPI_HOST",
]


def download_provider_configured() -> bool:
    s = get_settings()
    return bool(
        s.download_provider_base_url
        or s.download_provider
        or s.tiktok_api_key
        or s.rapidapi_key
        or s.rapidapi_host
    )


def download_provider_mode() -> str:
    s = get_settings()
    if s.download_provider_base_url:
        return "paid_provider"
    if s.tiktok_api_key:
        return "tiktok_api"
    if s.rapidapi_key or s.rapidapi_host:
        return "rapidapi"
    return "free_ytdlp"


def missing_download_provider_env() -> list[str]:
    s = get_settings()
    missing = []
    if not s.download_provider_base_url:
        missing.append("DOWNLOAD_PROVIDER_BASE_URL")
    if not s.download_provider:
        missing.append("DOWNLOAD_PROVIDER")
    if not s.tiktok_api_key:
        missing.append("TIKTOK_API_KEY")
    if not s.rapidapi_key:
        missing.append("RAPIDAPI_KEY")
    if not s.rapidapi_host:
        missing.append("RAPIDAPI_HOST")
    return missing


def download_provider_status() -> dict:
    s = get_settings()
    return {
        "active": download_provider_configured(),
        "mode": download_provider_mode(),
        "provider": s.download_provider or ("paid_provider" if s.download_provider_base_url else "yt-dlp"),
        "paid_provider": bool(s.download_provider_base_url),
        "download_provider_base_url_configured": bool(s.download_provider_base_url),
        "download_provider_api_key_configured": bool(s.download_provider_api_key),
        "tiktok_api_key_configured": bool(s.tiktok_api_key),
        "rapidapi_key_configured": bool(s.rapidapi_key),
        "rapidapi_host_configured": bool(s.rapidapi_host),
        "missing_env": missing_download_provider_env(),
        "required_env_any_of": DOWNLOAD_PROVIDER_ENV_VARS,
    }


def provider_headers() -> dict:
    s = get_settings()
    headers = {"Content-Type": "application/json"}
    api_key = s.download_provider_api_key or s.tiktok_api_key or s.rapidapi_key
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
        headers["X-API-Key"] = api_key
    if s.rapidapi_key:
        headers["X-RapidAPI-Key"] = s.rapidapi_key
    if s.rapidapi_host:
        headers["X-RapidAPI-Host"] = s.rapidapi_host
    return headers


async def process_with_provider(service: str, url: str, job_id: int, max_file_bytes: int) -> dict:
    s = get_settings()
    try:
        if s.download_provider_base_url:
            payload = {"service": service, "url": url, "job_id": job_id, "max_file_bytes": max_file_bytes}
            async with httpx.AsyncClient(timeout=s.download_timeout_seconds) as client:
                response = await client.post(f"{s.download_provider_base_url.rstrip('/')}/jobs", headers=provider_headers(), json=payload)
            if response.status_code >= 400:
                raise RuntimeError(f"Download provider rejected request: HTTP {response.status_code} {response.text[:500]}")
            try:
                return response.json()
            except ValueError as exc:
                raise RuntimeError("Download provider returned invalid JSON") from exc
        return await asyncio.to_thread(yt_dlp_extract, service, url, max_file_bytes, s.download_timeout_seconds)
    except Exception as exc:
        logger.exception(
            "Download provider failed",
            extra={
                "service": service,
                "job_id": job_id,
                "provider_mode": download_provider_mode(),
                "missing_env": missing_download_provider_env(),
                "error": str(exc),
            },
        )
        raise AppError(DOWNLOAD_USER_MESSAGE, code=503, error_type="DOWNLOAD_PROVIDER_ERROR") from exc


def yt_dlp_extract(service: str, url: str, max_file_bytes: int, timeout_seconds: int) -> dict:
    try:
        import yt_dlp
    except ImportError as exc:
        raise RuntimeError("yt-dlp is not installed") from exc
    audio_only = service.endswith("_mp3")
    options = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "skip_download": True,
        "nocheckcertificate": False,
        "socket_timeout": timeout_seconds,
        "max_filesize": max_file_bytes,
        "format": "ba/b" if audio_only else "bv*+ba/b",
        "cachedir": False,
    }
    with yt_dlp.YoutubeDL(options) as ydl:
        info = ydl.extract_info(url, download=False)
    output_url = direct_url(info, audio_only)
    if not output_url:
        raise RuntimeError("yt-dlp did not return a direct downloadable URL")
    file_size = info.get("filesize") or info.get("filesize_approx")
    return {
        "status": "COMPLETED",
        "output_url": output_url,
        "output_metadata": {
            "provider": "yt-dlp",
            "service": service,
            "title": info.get("title"),
            "ext": info.get("ext"),
            "format_id": info.get("format_id"),
            "acodec": info.get("acodec"),
            "vcodec": info.get("vcodec"),
            "duration": info.get("duration"),
            "filesize": file_size,
            "webpage_url": info.get("webpage_url"),
        },
        "file_size": file_size,
    }


def direct_url(info: dict, audio_only: bool) -> str | None:
    if info.get("url"):
        return info["url"]
    formats = info.get("formats") or []
    if audio_only:
        for item in reversed(formats):
            if item.get("url") and item.get("acodec") not in (None, "none"):
                return item["url"]
    for item in reversed(formats):
        if item.get("url") and item.get("vcodec") not in (None, "none"):
            return item["url"]
    for item in reversed(formats):
        if item.get("url"):
            return item["url"]
    return None
