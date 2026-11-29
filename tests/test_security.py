import pytest

from backend.utils.security import base64_decode, base64_encode, hash_api_key, hash_password, verify_password
from backend.utils.validators import sanitize_filename, validate_downloader_url, validate_http_url


def test_password_hashing():
    hashed = hash_password("password123")
    assert hashed != "password123"
    assert verify_password("password123", hashed)
    assert not verify_password("wrong", hashed)


def test_api_key_hash_is_not_plaintext():
    key = "ayaka_" + "a" * 32
    hashed = hash_api_key(key)
    assert key not in hashed
    assert len(hashed) == 64


def test_base64():
    assert base64_decode(base64_encode("hello")) == "hello"
    with pytest.raises(ValueError):
        base64_decode("not-valid-base64!!!")


@pytest.mark.parametrize("url", ["http://localhost", "http://127.0.0.1", "http://169.254.169.254", "http://0.0.0.0", "http://[::1]", "http://192.168.1.1", "http://10.0.0.1", "http://172.16.0.1", "http://user:pass@example.com", "file:///etc/passwd", "http://example.internal"])
def test_ssrf_blocked(url):
    with pytest.raises(ValueError):
        validate_http_url(url)


def test_only_http_https_and_public_hostname():
    with pytest.raises(ValueError):
        validate_http_url("ftp://example.com")
    with pytest.raises(ValueError):
        validate_http_url("not-a-url")


def test_downloader_domain_validation():
    with pytest.raises(ValueError):
        validate_downloader_url("youtube", "https://evil.example.com/video")
    with pytest.raises(ValueError):
        validate_downloader_url("tiktok", "http://127.0.0.1/video")


def test_sanitize_filename():
    assert sanitize_filename("../evil.png") == "evil.png"
    assert sanitize_filename("hello world!.png") == "hello world_.png"
    with pytest.raises(ValueError):
        sanitize_filename("..")
