from sqlalchemy import JSON, BigInteger, Boolean, Column, DateTime, ForeignKey, Integer, Numeric, String, Text, func

from backend.models.base import Base, TimestampMixin


class Plan(Base, TimestampMixin):
    __tablename__ = "plans"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    code = Column(String(64), nullable=False, unique=True, index=True)
    name = Column(String(128), nullable=False)
    description = Column(Text)
    price = Column(Numeric(12, 2), nullable=False, default=0)
    currency = Column(String(8), nullable=False, default="IDR")
    request_limit = Column(Integer)
    max_api_keys = Column(Integer)
    history_limit = Column(Integer)
    duration_days = Column(Integer)
    is_active = Column(Boolean, nullable=False, default=True, index=True)
    is_public = Column(Boolean, nullable=False, default=True, index=True)
    features = Column(JSON, nullable=False, default=list)
    sort_order = Column(Integer, nullable=False, default=0, index=True)


class Subscription(Base, TimestampMixin):
    __tablename__ = "subscriptions"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    plan_id = Column(BigInteger, ForeignKey("plans.id", ondelete="RESTRICT"), nullable=False, index=True)
    status = Column(String(32), nullable=False, default="ACTIVE", index=True)
    starts_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    ends_at = Column(DateTime(timezone=True), index=True)
    cancelled_at = Column(DateTime(timezone=True))
