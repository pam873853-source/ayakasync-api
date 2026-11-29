import mimetypes
from dataclasses import dataclass

import boto3
from botocore.config import Config

from backend.config import get_settings
from backend.utils.response import AppError


@dataclass
class StoredObject:
    key: str
    url: str | None


def object_storage_configured() -> bool:
    s = get_settings()
    return bool(s.object_storage_endpoint and s.object_storage_access_key and s.object_storage_secret_key and s.object_storage_bucket)


def s3_client():
    s = get_settings()
    if not object_storage_configured():
        raise AppError("Object storage is not configured", code=503, error_type="OBJECT_STORAGE_NOT_CONFIGURED")
    return boto3.client(
        "s3",
        endpoint_url=s.object_storage_endpoint,
        aws_access_key_id=s.object_storage_access_key,
        aws_secret_access_key=s.object_storage_secret_key,
        region_name=s.object_storage_region,
        config=Config(signature_version="s3v4"),
    )


def upload_bytes(key: str, data: bytes, content_type: str) -> StoredObject:
    s = get_settings()
    client = s3_client()
    client.put_object(
        Bucket=s.object_storage_bucket,
        Key=key,
        Body=data,
        ContentType=content_type,
    )
    url = None
    if s.object_storage_public_base_url:
        url = f"{s.object_storage_public_base_url.rstrip('/')}/{key}"
    return StoredObject(key=key, url=url)


def presigned_url(key: str, expires_seconds: int = 3600) -> str:
    s = get_settings()
    client = s3_client()
    return client.generate_presigned_url(
        "get_object",
        Params={"Bucket": s.object_storage_bucket, "Key": key},
        ExpiresIn=expires_seconds,
    )


def guess_content_type(filename: str, fallback: str = "application/octet-stream") -> str:
    return mimetypes.guess_type(filename)[0] or fallback
