import pytest

from backend.models import User
from backend.services import auth_service
from backend.utils.security import hash_password, verify_password


def test_register_hashes_password_and_assigns_user_role(db):
    user = auth_service.register_user(db, "alice", "alice@example.com", "password123", "Alice")
    db.flush()
    assert user.password_hash != "password123"
    assert verify_password("password123", user.password_hash)
    assert not verify_password("wrong-password", user.password_hash)
    assert user.role == "user"
    assert user.is_active is True


def test_register_rejects_existing_user(db):
    auth_service.register_user(db, "AyakaSync", "ayakasync@example.com", "password123", None)
    db.flush()
    with pytest.raises(ValueError, match="user sudah ada"):
        auth_service.register_user(db, "AyakaSync", "other@example.com", "password123", None)
    with pytest.raises(ValueError, match="user sudah ada"):
        auth_service.register_user(db, "OtherUser", "ayakasync@example.com", "password123", None)


def test_login_and_session(db):
    user = auth_service.register_user(db, "alice", "alice@example.com", "password123", None)
    db.flush()
    authenticated = auth_service.authenticate_user(db, "alice", "password123")
    assert authenticated.id == user.id
    token, csrf = auth_service.create_session(db, authenticated, "127.0.0.1", "pytest")
    db.flush()
    assert token
    assert csrf
    assert auth_service.get_user_by_session(db, token).id == user.id
    auth_service.revoke_session(db, token)
    assert auth_service.get_user_by_session(db, token) is None


def test_change_password(db):
    user = User(username="alice", email="alice@example.com", password_hash=hash_password("password123"), role="user", is_active=True, is_suspended=False)
    db.add(user)
    db.flush()
    auth_service.change_password(db, user, "password123", "new-password-123")
    assert verify_password("new-password-123", user.password_hash)
    assert user.must_change_password is False
