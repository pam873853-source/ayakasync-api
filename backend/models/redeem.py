from sqlalchemy import JSON, BigInteger, Boolean, Column, DateTime, ForeignKey, Integer, Numeric, String

from backend.models.base import Base, TimestampMixin


class RedeemCode(Base, TimestampMixin):
    __tablename__ = "redeem_codes"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    code = Column(String(32), nullable=False, unique=True, index=True)
    discount_type = Column(String(16), nullable=False, default="PERCENTAGE")
    discount_value = Column(Numeric(12, 2), nullable=False, default=0)
    applicable_plans = Column(JSON, nullable=False, default=list)
    max_uses = Column(Integer)
    per_user_limit = Column(Integer, nullable=False, default=1)
    used_count = Column(Integer, nullable=False, default=0)
    expires_at = Column(DateTime(timezone=True), index=True)
    is_active = Column(Boolean, nullable=False, default=True, index=True)
    created_by = Column(BigInteger, ForeignKey("users.id", ondelete="SET NULL"), index=True)


class RedeemHistory(Base, TimestampMixin):
    __tablename__ = "redeem_history"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    redeem_code_id = Column(BigInteger, ForeignKey("redeem_codes.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    payment_id = Column(BigInteger, ForeignKey("payments.id", ondelete="SET NULL"), index=True)
    discount_amount = Column(Numeric(12, 2), nullable=False, default=0)
    amount_before = Column(Numeric(12, 2), nullable=False, default=0)
    amount_after = Column(Numeric(12, 2), nullable=False, default=0)
