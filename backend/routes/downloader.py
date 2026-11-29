from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from backend.config import get_settings
from backend.database import get_db
from backend.downloader import job_public, process_download, spotify_preview, spotify_track
from backend.middleware.api_auth import require_api_key
from backend.schemas.downloader import DownloadRequest
from backend.services.endpoint_service import find_endpoint_by_path
from backend.utils.response import AppError, success
from backend.utils.validators import validate_downloader_url

router = APIRouter(tags=["Downloader"])


def make_downloader_route(router: APIRouter, path: str, service: str, allowed: str):
    async def route(payload: DownloadRequest, request: Request, db: Session = Depends(get_db), key=Depends(require_api_key)):
        try:
            url = validate_downloader_url(allowed, payload.url)
        except ValueError as exc:
            raise AppError(str(exc), code=400, error_type="INVALID_URL") from exc
        endpoint = find_endpoint_by_path(db, "POST", path)
        user = request.state.user
        try:
            job = await process_download(db, service, url, user, key, endpoint.id if endpoint else None, get_settings().download_max_file_bytes)
            db.commit()
            db.refresh(job)
            return success("Download request processed", job_public(job))
        except AppError:
            db.commit()
            raise
    route.__name__ = service
    router.add_api_route(path, route, methods=["POST"], name=service)
    return route


make_downloader_route(router, "/api/downloader/tiktok/mp3", "tiktok_mp3", "tiktok")
make_downloader_route(router, "/api/downloader/tiktok/mp4", "tiktok_mp4", "tiktok")
make_downloader_route(router, "/api/downloader/youtube/mp3", "youtube_mp3", "youtube")
make_downloader_route(router, "/api/downloader/youtube/mp4", "youtube_mp4", "youtube")
make_downloader_route(router, "/api/downloader/instagram", "instagram", "instagram")


@router.get("/api/downloader/spotify")
async def spotify_metadata(url: str = Query(min_length=1, max_length=2048), key=Depends(require_api_key)):
    try:
        track = await spotify_track(url)
    except ValueError as exc:
        raise AppError(str(exc), code=400, error_type="INVALID_URL") from exc
    return success("Spotify metadata retrieved", {"track": track})


@router.get("/api/downloader/spotify/preview")
async def spotify_preview_endpoint(url: str = Query(min_length=1, max_length=2048), key=Depends(require_api_key)):
    try:
        preview = await spotify_preview(url)
    except ValueError as exc:
        raise AppError(str(exc), code=400, error_type="INVALID_URL") from exc
    return success("Spotify preview retrieved", preview)
