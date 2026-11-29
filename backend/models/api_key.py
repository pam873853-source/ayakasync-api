from sqlalchemy import BigInteger, Boolean, Column, ForeignKey, String, Text, DateTime

from backend.models.base import Base, TimestampMixin


class APIKey(Base, TimestampMixin):
    __tablename__ = "api_keys"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(128), nullable=False)
    key_prefix = Column(String(32), nullable=False, index=True)
    key_hash = Column(String(128), nullable=False, unique=True, index=True)
    last4 = Column(String(4), nullable=False)
    is_active = Column(Boolean, nullable=False, default=True, index=True)
    revoked_at = Column(DateTime(timezone=True), index=True)
    expires_at = Column(DateTime(timezone=True), index=True)
    last_used_at = Column(DateTime(timezone=True), index=True)
    request_count = Column(BigInteger, nullable=False, default=0)
    max_requests = Column(BigInteger)
