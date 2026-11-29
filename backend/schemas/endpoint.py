from pydantic import BaseModel, Field


class EndpointPublic(BaseModel):
    id: int
    slug: str
    name: str
    description: str
    category: str
    method: str
    path: str
    is_active: bool
    is_public: bool
    requires_api_key: bool
    parameters: list
    request_example: dict
    response_example: dict
    request_limit: int | None
    provider: str | None
    sort_order: int


class EndpointCreate(BaseModel):
    slug: str = Field(min_length=1, max_length=128)
    name: str = Field(min_length=1, max_length=255)
    description: str = ""
    category: str = Field(min_length=1, max_length=64)
    method: str = Field(pattern="^(GET|POST|PUT|PATCH|DELETE|UPLOAD)$")
    path: str = Field(min_length=1, max_length=512)
    is_active: bool = True
    is_public: bool = False
    requires_api_key: bool = True
    parameters: list = Field(default_factory=list)
    request_example: dict = Field(default_factory=dict)
    response_example: dict = Field(default_factory=dict)
    request_limit: int | None = None
    provider: str | None = None
    sort_order: int = 0


class EndpointUpdate(BaseModel):
    slug: str | None = None
    name: str | None = None
    description: str | None = None
    category: str | None = None
    method: str | None = Field(default=None, pattern="^(GET|POST|PUT|PATCH|DELETE|UPLOAD)$")
    path: str | None = None
    is_active: bool | None = None
    is_public: bool | None = None
    requires_api_key: bool | None = None
    parameters: list | None = None
    request_example: dict | None = None
    response_example: dict | None = None
    request_limit: int | None = None
    provider: str | None = None
    sort_order: int | None = None


class TryItRequest(BaseModel):
    params: dict = Field(default_factory=dict)
    body: dict = Field(default_factory=dict)
    api_key: str | None = None
