from sqlalchemy import JSON, BigInteger, Boolean, Column, DateTime, ForeignKey, String, Text, func

from backend.models.base import Base, TimestampMixin


class Session(Base, TimestampMixin):
    __tablename__ = "sessions"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    session_token_hash = Column(String(128), nullable=False, unique=True, index=True)
    csrf_token = Column(String(128), nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False, index=True)
    revoked_at = Column(DateTime(timezone=True), index=True)
    ip_address = Column(String(64))
    user_agent = Column(Text)


class PasswordResetToken(Base, TimestampMixin):
    __tablename__ = "password_reset_tokens"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash = Column(String(128), nullable=False, unique=True, index=True)
    expires_at = Column(DateTime(timezone=True), nullable=False, index=True)
    used_at = Column(DateTime(timezone=True), index=True)


class AdminLog(Base, TimestampMixin):
    __tablename__ = "admin_logs"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    admin_user_id = Column(BigInteger, ForeignKey("users.id", ondelete="SET NULL"), index=True)
    action = Column(String(128), nullable=False, index=True)
    entity_type = Column(String(64), nullable=False, index=True)
    entity_id = Column(String(128), index=True)
    metadata = Column(JSON, nullable=False, default=dict)
    ip_address = Column(String(64))


class SystemSetting(Base, TimestampMixin):
    __tablename__ = "system_settings"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    key = Column(String(128), nullable=False, unique=True, index=True)
    value = Column(JSON, nullable=False, default=dict)


class ShortURL(Base, TimestampMixin):
    __tablename__ = "short_urls"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.id", ondelete="SET NULL"), index=True)
    code = Column(String(32), nullable=False, unique=True, index=True)
    target_url = Column(Text, nullable=False)
    click_count = Column(BigInteger, nullable=False, default=0)
    expires_at = Column(DateTime(timezone=True), index=True)
    is_active = Column(Boolean, nullable=False, default=True, index=True)
