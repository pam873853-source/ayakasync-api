from pydantic import BaseModel, Field


class APIKeyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=128)


class APIKeyRename(BaseModel):
    name: str = Field(min_length=1, max_length=128)


class APIKeyPublic(BaseModel):
    id: int
    name: str
    key_prefix: str
    last4: str
    is_active: bool
    revoked_at: str | None
    expires_at: str | None
    last_used_at: str | None
    request_count: int
    max_requests: int | None
    created_at: str


class APIKeyCreated(APIKeyPublic):
    key: str
