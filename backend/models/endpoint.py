from sqlalchemy import JSON, BigInteger, Boolean, Column, DateTime, ForeignKey, Integer, String, Text, func

from backend.models.base import Base, TimestampMixin


class APIEndpoint(Base, TimestampMixin):
    __tablename__ = "api_endpoints"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    slug = Column(String(128), nullable=False, unique=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=False, default="")
    category = Column(String(64), nullable=False, index=True)
    method = Column(String(16), nullable=False, index=True)
    path = Column(Text, nullable=False, index=True)
    is_active = Column(Boolean, nullable=False, default=True, index=True)
    is_public = Column(Boolean, nullable=False, default=False, index=True)
    requires_api_key = Column(Boolean, nullable=False, default=True, index=True)
    parameters = Column(JSON, nullable=False, default=list)
    request_example = Column(JSON, nullable=False, default=dict)
    response_example = Column(JSON, nullable=False, default=dict)
    request_limit = Column(Integer)
    provider = Column(String(128))
    sort_order = Column(Integer, nullable=False, default=0, index=True)
    created_by = Column(BigInteger, ForeignKey("users.id", ondelete="SET NULL"), index=True)


class APIRequest(Base, TimestampMixin):
    __tablename__ = "api_requests"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.id", ondelete="SET NULL"), index=True)
    api_key_id = Column(BigInteger, ForeignKey("api_keys.id", ondelete="SET NULL"), index=True)
    endpoint_id = Column(BigInteger, ForeignKey("api_endpoints.id", ondelete="SET NULL"), index=True)
    method = Column(String(16), nullable=False)
    path = Column(Text, nullable=False)
    status_code = Column(Integer, nullable=False)
    success = Column(Boolean, nullable=False)
    response_time_ms = Column(Integer, nullable=False, default=0)
    request_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), index=True)


class RequestLog(Base, TimestampMixin):
    __tablename__ = "request_logs"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    api_request_id = Column(BigInteger, ForeignKey("api_requests.id", ondelete="SET NULL"), index=True)
    user_id = Column(BigInteger, ForeignKey("users.id", ondelete="SET NULL"), index=True)
    api_key_id = Column(BigInteger, ForeignKey("api_keys.id", ondelete="SET NULL"), index=True)
    endpoint_id = Column(BigInteger, ForeignKey("api_endpoints.id", ondelete="SET NULL"), index=True)
    method = Column(String(16), nullable=False)
    path = Column(Text, nullable=False)
    query_params = Column(JSON, nullable=False, default=dict)
    request_headers = Column(JSON, nullable=False, default=dict)
    request_body = Column(JSON)
    ip_address = Column(String(64))
    user_agent = Column(Text)
    status_code = Column(Integer, nullable=False, index=True)
    error_code = Column(String(64))
    error_message = Column(Text)
