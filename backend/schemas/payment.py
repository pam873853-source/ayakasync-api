from pydantic import BaseModel, Field


class PaymentCreate(BaseModel):
    plan_code: str = Field(min_length=1, max_length=64)
    redeem_code: str | None = Field(default=None, max_length=32)


class PaymentReject(BaseModel):
    reason: str = Field(min_length=1, max_length=512)


class PaymentPublic(BaseModel):
    id: int
    user_id: int
    plan_id: int
    order_number: str
    amount: str
    discount_amount: str
    currency: str
    status: str
    provider: str
    rejection_reason: str | None
    reviewed_at: str | None
    paid_at: str | None
    created_at: str


class PaymentProofPublic(BaseModel):
    id: int
    payment_id: int
    content_type: str
    file_size: int
    original_filename: str
    object_url: str | None
    created_at: str
