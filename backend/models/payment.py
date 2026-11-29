from sqlalchemy import JSON, BigInteger, Column, DateTime, ForeignKey, Numeric, String, Text

from backend.models.base import Base, TimestampMixin


class Payment(Base, TimestampMixin):
    __tablename__ = "payments"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    plan_id = Column(BigInteger, ForeignKey("plans.id", ondelete="RESTRICT"), nullable=False, index=True)
    order_number = Column(String(64), nullable=False, unique=True, index=True)
    amount = Column(Numeric(12, 2), nullable=False, default=0)
    discount_amount = Column(Numeric(12, 2), nullable=False, default=0)
    currency = Column(String(8), nullable=False, default="IDR")
    status = Column(String(32), nullable=False, default="PENDING", index=True)
    redeem_code_id = Column(BigInteger, ForeignKey("redeem_codes.id", ondelete="SET NULL"), index=True)
    provider = Column(String(64), nullable=False, default="qr_manual")
    provider_reference = Column(Text)
    rejection_reason = Column(Text)
    reviewed_by = Column(BigInteger, ForeignKey("users.id", ondelete="SET NULL"), index=True)
    reviewed_at = Column(DateTime(timezone=True))
    paid_at = Column(DateTime(timezone=True))
    expires_at = Column(DateTime(timezone=True))


class PaymentProof(Base, TimestampMixin):
    __tablename__ = "payment_proofs"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    payment_id = Column(BigInteger, ForeignKey("payments.id", ondelete="CASCADE"), nullable=False, index=True)
    uploaded_by = Column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    object_key = Column(Text, nullable=False, unique=True, index=True)
    object_url = Column(Text)
    content_type = Column(String(128), nullable=False)
    file_size = Column(BigInteger, nullable=False)
    sha256 = Column(String(64), nullable=False)
    original_filename = Column(Text, nullable=False)
