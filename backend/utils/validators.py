import ipaddress
import re
import socket
from pathlib import Path
from urllib.parse import urlparse

ALLOWED_DOWNLOAD_DOMAINS = {
    "tiktok": {"tiktok.com", "www.tiktok.com", "vm.tiktok.com", "vt.tiktok.com"},
    "youtube": {"youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be"},
    "instagram": {"instagram.com", "www.instagram.com"},
    "spotify": {"open.spotify.com", "spotify.com", "www.spotify.com"},
}

ALLOWED_PROOF_CONTENT_TYPES = {"image/png", "image/jpeg", "image/webp", "application/pdf"}
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def validate_http_url(url: str) -> str:
    if not isinstance(url, str) or not url.strip():
        raise ValueError("URL is required")
    parsed = urlparse(url.strip())
    if parsed.scheme not in {"http", "https"}:
        raise ValueError("Only http and https URLs are allowed")
    if not parsed.hostname:
        raise ValueError("URL hostname is required")
    if parsed.username or parsed.password:
        raise ValueError("URLs with embedded credentials are not allowed")
    hostname = parsed.hostname.strip().lower().rstrip(".")
    if hostname in {"localhost", "localhost.localdomain"} or hostname.endswith(".localhost"):
        raise ValueError("localhost URLs are not allowed")
    if hostname.endswith(".local") or hostname.endswith(".internal"):
        raise ValueError("internal hostnames are not allowed")
    try:
        ip = ipaddress.ip_address(hostname.strip("[]"))
        if not is_public_ip(ip):
            raise ValueError("private, loopback, link-local, reserved, or multicast IPs are not allowed")
    except ValueError as exc:
        if str(exc) in {
            "private, loopback, link-local, reserved, or multicast IPs are not allowed",
        }:
            raise
        try:
            infos = socket.getaddrinfo(hostname, parsed.port or (443 if parsed.scheme == "https" else 80), type=socket.SOCK_STREAM)
        except socket.gaierror as exc:
            raise ValueError("hostname cannot be resolved") from exc
        for info in infos:
            address = info[4][0]
            try:
                resolved_ip = ipaddress.ip_address(address.strip("[]"))
            except ValueError:
                continue
            if not is_public_ip(resolved_ip):
                raise ValueError("hostname resolves to a private, loopback, link-local, reserved, or multicast IP")
    return url.strip()


def is_public_ip(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    return not (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_reserved
        or ip.is_multicast
        or ip.is_unspecified
        or ip.version == 6 and ip.ipv4_mapped is not None and not is_public_ip(ip.ipv4_mapped)
    )


def validate_downloader_url(service: str, url: str) -> str:
    url = validate_http_url(url)
    parsed = urlparse(url)
    hostname = parsed.hostname or ""
    allowed = ALLOWED_DOWNLOAD_DOMAINS[service]
    if hostname.lower().rstrip(".") not in allowed:
        raise ValueError(f"URL hostname is not allowed for {service}")
    return url


def validate_email(email: str) -> str:
    email = email.strip().lower()
    if not EMAIL_RE.match(email):
        raise ValueError("Invalid email address")
    return email


def validate_username(username: str) -> str:
    username = username.strip()
    if len(username) < 3 or len(username) > 64:
        raise ValueError("Username must be between 3 and 64 characters")
    if not re.match(r"^[A-Za-z0-9_.@ -]+$", username):
        raise ValueError("Username contains invalid characters")
    return username


def validate_password(password: str) -> str:
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters")
    if len(password) > 256:
        raise ValueError("Password is too long")
    return password


def sanitize_filename(filename: str) -> str:
    name = Path(filename).name.strip()
    name = re.sub(r"[^A-Za-z0-9_. -]", "_", name)
    if not name or name in {".", ".."}:
        raise ValueError("Invalid filename")
    return name[:255]


def validate_proof_file(content_type: str, file_size: int, max_bytes: int, filename: str) -> None:
    if content_type.lower() not in ALLOWED_PROOF_CONTENT_TYPES:
        raise ValueError("Unsupported proof content type")
    if file_size <= 0:
        raise ValueError("Uploaded file is empty")
    if file_size > max_bytes:
        raise ValueError("Uploaded file exceeds size limit")
    sanitize_filename(filename)
