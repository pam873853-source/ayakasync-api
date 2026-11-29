import base64
import binascii
import hashlib
import hmac
import json
import secrets
from typing import Any

import bcrypt

from backend.config import get_settings

PASSWORD_HASH_ROUNDS = 12
API_KEY_PREFIX = "ayaka_"
REDEEM_PREFIX = "AYK-"


def hash_password(password: str) -> str:
    password_bytes = password.encode("utf-8")[:72]
    return bcrypt.hashpw(password_bytes, bcrypt.gensalt(rounds=PASSWORD_HASH_ROUNDS)).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    if not password or not password_hash:
        return False
    try:
        return bcrypt.checkpw(password.encode("utf-8")[:72], password_hash.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def sha256_hex(value: str | bytes) -> str:
    if isinstance(value, str):
        value = value.encode("utf-8")
    return hashlib.sha256(value).hexdigest()


def hmac_hex(value: str, secret: str) -> str:
    return hmac.new(secret.encode("utf-8"), value.encode("utf-8"), hashlib.sha256).hexdigest()


def session_secret() -> str:
    s = get_settings()
    secret = s.session_secret or s.secret_key
    if not secret:
        raise RuntimeError("SESSION_SECRET or SECRET_KEY must be configured")
    return secret


def generate_session_token() -> str:
    return secrets.token_urlsafe(48)


def hash_session_token(token: str) -> str:
    return hmac_hex(token, session_secret())


def generate_csrf_token() -> str:
    return secrets.token_urlsafe(32)


def generate_api_key() -> str:
    return API_KEY_PREFIX + secrets.token_hex(16)


def hash_api_key(key: str) -> str:
    return sha256_hex(key)


def api_key_prefix(key: str) -> str:
    return key[:12]


def generate_reset_token() -> str:
    return secrets.token_urlsafe(48)


def hash_reset_token(token: str) -> str:
    return sha256_hex(token)


def generate_redeem_code() -> str:
    return REDEEM_PREFIX + f"{secrets.randbelow(1_000_000):06d}"


def generate_order_number() -> str:
    return "AYK-PAY-" + secrets.token_hex(8).upper()


def generate_short_code() -> str:
    return secrets.token_urlsafe(8).replace("-", "").replace("_", "")[:10]


def constant_time_compare(left: str, right: str) -> bool:
    return hmac.compare_digest(left.encode("utf-8"), right.encode("utf-8"))


def base64_encode(text: str) -> str:
    return base64.b64encode(text.encode("utf-8")).decode("ascii")


def base64_decode(text: str) -> str:
    try:
        decoded = base64.b64decode(text.encode("ascii"), validate=True)
        return decoded.decode("utf-8")
    except (binascii.Error, UnicodeDecodeError, ValueError) as exc:
        raise ValueError("Invalid Base64 input") from exc


def sanitize_headers(headers: dict[str, Any]) -> dict[str, Any]:
    blocked = {
        "authorization",
        "x-api-key",
        "cookie",
        "set-cookie",
        "x-csrf-token",
        "proxy-authorization",
    }
    safe = {}
    for key, value in headers.items():
        if key.lower() in blocked:
            safe[key] = "[REDACTED]"
        else:
            safe[key] = value
    return safe


def json_safe(value: Any) -> Any:
    try:
        json.dumps(value)
        return value
    except (TypeError, ValueError):
        return str(value)
