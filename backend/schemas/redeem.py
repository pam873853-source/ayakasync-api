from pydantic import BaseModel, Field


class RedeemValidate(BaseModel):
    code: str = Field(min_length=1, max_length=32)
    plan_code: str | None = Field(default=None, max_length=64)
    amount: str | None = None


class RedeemCreate(BaseModel):
    code: str | None = Field(default=None, max_length=32)
    discount_type: str = Field(pattern="^(PERCENTAGE|FIXED)$")
    discount_value: str = Field(min_length=1)
    applicable_plans: list[str] = Field(default_factory=list)
    max_uses: int | None = Field(default=None, ge=0)
    per_user_limit: int = Field(default=1, ge=0)
    expires_at: str | None = None
    is_active: bool = True


class RedeemUpdate(BaseModel):
    discount_type: str | None = Field(default=None, pattern="^(PERCENTAGE|FIXED)$")
    discount_value: str | None = None
    applicable_plans: list[str] | None = None
    max_uses: int | None = Field(default=None, ge=0)
    per_user_limit: int | None = Field(default=None, ge=0)
    expires_at: str | None = None
    is_active: bool | None = None


class RedeemGenerate(BaseModel):
    count: int = Field(default=1, ge=1, le=500)
    discount_type: str = Field(pattern="^(PERCENTAGE|FIXED)$")
    discount_value: str = Field(min_length=1)
    applicable_plans: list[str] = Field(default_factory=list)
    max_uses: int | None = Field(default=None, ge=0)
    per_user_limit: int = Field(default=1, ge=0)
    expires_at: str | None = None
