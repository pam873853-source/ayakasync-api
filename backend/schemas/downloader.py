from pydantic import BaseModel, Field


class DownloadRequest(BaseModel):
    url: str = Field(min_length=1, max_length=2048)


class SpotifyQuery(BaseModel):
    url: str = Field(min_length=1, max_length=2048)


class ShortenerRequest(BaseModel):
    url: str = Field(min_length=1, max_length=2048)
    expires_at: str | None = None


class Base64Request(BaseModel):
    text: str = Field(min_length=0, max_length=200000)
    action: str = Field(pattern="^(encode|decode)$")
