from datetime import datetime, timezone

from sqlalchemy.orm import Session

from backend.models import APIKey, DownloaderJob, User
from backend.services.downloader_service import download_provider_mode, process_with_provider
from backend.utils.response import AppError
from backend.utils.validators import validate_downloader_url

ALLOWED_SERVICE = {
    "tiktok_mp3": "tiktok",
    "tiktok_mp4": "tiktok",
    "youtube_mp3": "youtube",
    "youtube_mp4": "youtube",
    "instagram": "instagram",
}


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def job_public(job: DownloaderJob) -> dict:
    return {
        "id": job.id,
        "service": job.service,
        "source_url": job.source_url,
        "status": job.status,
        "provider": job.provider,
        "output_url": job.output_url,
        "output_object_key": job.output_object_key,
        "output_metadata": job.output_metadata or {},
        "error_code": job.error_code,
        "error_message": job.error_message,
        "file_size": job.file_size,
        "started_at": job.started_at.isoformat() if job.started_at else None,
        "completed_at": job.completed_at.isoformat() if job.completed_at else None,
        "created_at": job.created_at.isoformat(),
    }


async def process_download(db: Session, service: str, url: str, user: User | None, api_key: APIKey | None, endpoint_id: int | None, max_file_bytes: int) -> DownloaderJob:
    allowed = ALLOWED_SERVICE[service]
    url = validate_downloader_url(allowed, url)
    job = DownloaderJob(
        user_id=user.id if user else None,
        api_key_id=api_key.id if api_key else None,
        endpoint_id=endpoint_id,
        provider=download_provider_mode(),
        service=service,
        source_url=url,
        status="PROCESSING",
        started_at=utc_now(),
    )
    db.add(job)
    db.flush()
    try:
        result = await process_with_provider(service, url, job.id, max_file_bytes)
        status = str(result.get("status", "PENDING")).upper()
        if status == "COMPLETED":
            job.status = "COMPLETED"
            job.completed_at = utc_now()
            job.output_url = result.get("output_url")
            job.output_object_key = result.get("output_object_key")
            job.output_metadata = result.get("output_metadata") or {}
            job.file_size = result.get("file_size")
        elif status == "FAILED":
            job.status = "FAILED"
            job.error_code = result.get("error_code") or "DOWNLOAD_PROVIDER_ERROR"
            job.error_message = result.get("error_message")
            job.completed_at = utc_now()
        else:
            job.status = "PENDING"
            job.output_metadata = result.get("output_metadata") or {}
        db.add(job)
        return job
    except AppError as exc:
        job.status = "FAILED"
        job.error_code = exc.error_type
        job.error_message = exc.message
        job.completed_at = utc_now()
        db.add(job)
        raise
