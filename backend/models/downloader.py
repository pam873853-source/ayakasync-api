from sqlalchemy import JSON, BigInteger, Column, DateTime, ForeignKey, String, Text, func

from backend.models.base import Base, TimestampMixin


class DownloaderJob(Base, TimestampMixin):
    __tablename__ = "downloader_jobs"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.id", ondelete="SET NULL"), index=True)
    api_key_id = Column(BigInteger, ForeignKey("api_keys.id", ondelete="SET NULL"), index=True)
    endpoint_id = Column(BigInteger, ForeignKey("api_endpoints.id", ondelete="SET NULL"), index=True)
    provider = Column(String(128))
    service = Column(String(64), nullable=False, index=True)
    source_url = Column(Text, nullable=False)
    status = Column(String(32), nullable=False, default="PENDING", index=True)
    output_object_key = Column(Text)
    output_url = Column(Text)
    output_metadata = Column(JSON, nullable=False, default=dict)
    error_code = Column(String(64))
    error_message = Column(Text)
    file_size = Column(BigInteger)
    started_at = Column(DateTime(timezone=True))
    completed_at = Column(DateTime(timezone=True))
