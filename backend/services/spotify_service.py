import httpx

from backend.config import get_settings
from backend.utils.response import AppError
from backend.utils.validators import validate_downloader_url


def spotify_configured() -> bool:
    s = get_settings()
    return bool(s.spotify_client_id and s.spotify_client_secret)


def extract_track_id(url: str) -> str:
    url = validate_downloader_url("spotify", url)
    if url.startswith("spotify:track:"):
        return url.split("spotify:track:")[-1].split("?")[0]
    parts = url.split("/track/")
    if len(parts) != 2:
        raise AppError("Spotify track URL is required", code=400, error_type="INVALID_URL")
    track_id = parts[1].split("?")[0].split("/")[0].strip()
    if not track_id:
        raise AppError("Spotify track id is missing", code=400, error_type="INVALID_URL")
    return track_id


async def spotify_access_token() -> str:
    s = get_settings()
    if not spotify_configured():
        raise AppError("Spotify provider is not configured", code=503, error_type="SPOTIFY_NOT_CONFIGURED")
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(
            "https://accounts.spotify.com/api/token",
            data={"grant_type": "client_credentials"},
            auth=(s.spotify_client_id, s.spotify_client_secret),
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
    if response.status_code >= 400:
        raise AppError("Spotify authentication failed", code=502, error_type="SPOTIFY_ERROR")
    return response.json()["access_token"]


async def spotify_track(url: str) -> dict:
    track_id = extract_track_id(url)
    token = await spotify_access_token()
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.get(f"https://api.spotify.com/v1/tracks/{track_id}", headers={"Authorization": f"Bearer {token}"})
    if response.status_code >= 400:
        raise AppError("Spotify track request failed", code=502, error_type="SPOTIFY_ERROR")
    payload = response.json()
    album = payload.get("album") or {}
    images = album.get("images") or []
    return {
        "id": payload.get("id"),
        "title": payload.get("name"),
        "artists": [artist.get("name") for artist in payload.get("artists") or []],
        "album": album.get("name"),
        "album_release_date": album.get("release_date"),
        "artwork": images[0].get("url") if images else None,
        "duration_ms": payload.get("duration_ms"),
        "explicit": payload.get("explicit"),
        "external_urls": payload.get("external_urls"),
        "preview_url": payload.get("preview_url"),
        "is_playable": payload.get("is_playable"),
    }


async def spotify_preview(url: str) -> dict:
    track = await spotify_track(url)
    return {"preview_url": track.get("preview_url"), "title": track.get("title"), "artists": track.get("artists")}
