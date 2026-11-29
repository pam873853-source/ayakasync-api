from pydantic import BaseModel, Field


class PlanPublic(BaseModel):
    id: int
    code: str
    name: str
    description: str | None
    price: str
    currency: str
    request_limit: int | None
    max_api_keys: int | None
    history_limit: int | None
    duration_days: int | None
    is_active: bool
    is_public: bool
    features: list
    sort_order: int


class PlanUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    price: str | None = None
    currency: str | None = None
    request_limit: int | None = None
    max_api_keys: int | None = None
    history_limit: int | None = None
    duration_days: int | None = None
    is_active: bool | None = None
    is_public: bool | None = None
    features: list | None = None
    sort_order: int | None = None
