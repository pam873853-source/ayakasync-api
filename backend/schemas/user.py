from pydantic import BaseModel, EmailStr, Field


class ProfileUpdate(BaseModel):
    display_name: str | None = Field(default=None, max_length=128)
    email: EmailStr | None = None
    avatar_url: str | None = Field(default=None, max_length=512)


class UserPublic(BaseModel):
    id: int
    username: str
    email: EmailStr
    display_name: str | None
    role: str
    is_active: bool
    is_suspended: bool
    must_change_password: bool
    last_login_at: str | None
    created_at: str
