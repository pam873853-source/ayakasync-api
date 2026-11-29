from sqlalchemy import BigInteger, Boolean, Column, String, Text, DateTime

from backend.models.base import Base, TimestampMixin


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    username = Column(String(64), nullable=False, unique=True, index=True)
    email = Column(String(255), nullable=False, unique=True, index=True)
    display_name = Column(String(128))
    password_hash = Column(Text, nullable=False)
    role = Column(String(32), nullable=False, default="user", index=True)
    avatar_url = Column(Text)
    is_active = Column(Boolean, nullable=False, default=True, index=True)
    is_suspended = Column(Boolean, nullable=False, default=False, index=True)
    must_change_password = Column(Boolean, nullable=False, default=False)
    email_verified_at = Column(DateTime(timezone=True))
    last_login_at = Column(DateTime(timezone=True))
