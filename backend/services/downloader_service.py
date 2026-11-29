import httpx

from backend.config import get_settings
from backend.utils.response import AppError


def download_provider_configured() -> bool:
    s = get_settings()
    return bool(s.download_provider_base_url)


def provider_headers() -> dict:
    s = get_settings()
    headers = {"Content-Type": "application/json"}
    if s.download_provider_api_key:
        headers["Authorization"] = f"Bearer {s.download_provider_api_key}"
        headers["X-API-Key"] = s.download_provider_api_key
    return headers


async def process_with_provider(service: str, url: str, job_id: int, max_file_bytes: int) -> dict:
    s = get_settings()
    if not download_provider_configured():
        raise AppError("Download provider is not configured", code=503, error_type="DOWNLOAD_PROVIDER_NOT_CONFIGURED")
    payload = {"service": service, "url": url, "job_id": job_id, "max_file_bytes": max_file_bytes}
    async with httpx.AsyncClient(timeout=s.download_timeout_seconds) as client:
        response = await client.post(f"{s.download_provider_base_url.rstrip('/')}/jobs", headers=provider_headers(), json=payload)
    if response.status_code >= 400:
        raise AppError("Download provider rejected the request", code=502, error_type="DOWNLOAD_PROVIDER_ERROR")
    try:
        data = response.json()
    except ValueError as exc:
        raise AppError("Download provider returned invalid JSON", code=502, error_type="DOWNLOAD_PROVIDER_ERROR") from exc
    return data
