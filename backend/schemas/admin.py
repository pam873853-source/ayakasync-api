from pydantic import BaseModel


class AdminUserUpdate(BaseModel):
    role: str | None = None
    is_active: bool | None = None
    is_suspended: bool | None = None
    must_change_password: bool | None = None


class AdminLogPublic(BaseModel):
    id: int
    admin_user_id: int | None
    action: str
    entity_type: str
    entity_id: str | None
    metadata: dict
    created_at: str


class SystemSettingUpdate(BaseModel):
    key: str
    value: dict | list | str | int | bool | None
