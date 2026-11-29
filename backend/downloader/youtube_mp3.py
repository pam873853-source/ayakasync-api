from sqlalchemy.orm import Session

from backend.downloader.provider import process_download
from backend.models import APIKey, DownloaderJob, User


async def process(db: Session, url: str, user: User | None, api_key: APIKey | None, endpoint_id: int | None, max_file_bytes: int) -> DownloaderJob:
    return await process_download(db, "youtube_mp3", url, user, api_key, endpoint_id, max_file_bytes)
