from backend.models import User
from backend.services import api_key_service
from backend.utils.security import hash_api_key


def make_user(db):
    user = User(username="keyuser", email="key@example.com", password_hash="hashed", role="user", is_active=True, is_suspended=False)
    db.add(user)
    db.flush()
    return user


def test_api_key_format_hash_validate_revoke(db):
    user = make_user(db)
    key, raw_key = api_key_service.create_api_key(db, user, "production")
    db.flush()
    assert raw_key.startswith("ayaka_")
    assert key.key_hash == hash_api_key(raw_key)
    assert key.key_hash != raw_key
    assert key.key_prefix == raw_key[:12]
    assert key.last4 == raw_key[-4:]
    assert api_key_service.validate_api_key(db, raw_key).id == key.id
    api_key_service.revoke_api_key(db, user.id, key.id)
    assert api_key_service.validate_api_key(db, raw_key) is None


def test_regenerate_invalidates_old_key(db):
    user = make_user(db)
    key, old_key = api_key_service.create_api_key(db, user, "regen")
    db.flush()
    key, new_key = api_key_service.regenerate_api_key(db, user.id, key.id)
    assert new_key != old_key
    assert key.key_hash == hash_api_key(new_key)
    assert api_key_service.validate_api_key(db, old_key) is None
    assert api_key_service.validate_api_key(db, new_key).id == key.id


def test_rename_and_delete(db):
    user = make_user(db)
    key, raw_key = api_key_service.create_api_key(db, user, "old")
    db.flush()
    key = api_key_service.rename_api_key(db, user.id, key.id, "new")
    assert key.name == "new"
    api_key_service.delete_api_key(db, user.id, key.id)
    db.flush()
    assert api_key_service.validate_api_key(db, raw_key) is None
