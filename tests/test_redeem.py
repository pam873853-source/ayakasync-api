from backend.models import User
from backend.services import redeem_service
from backend.models import RedeemCode


def make_redeem(code="AYK-482913", discount_type="PERCENTAGE", discount_value="30", **kwargs):
    return RedeemCode(code=code, discount_type=discount_type, discount_value=discount_value, applicable_plans=kwargs.get("applicable_plans", []), max_uses=kwargs.get("max_uses"), per_user_limit=kwargs.get("per_user_limit", 1), used_count=kwargs.get("used_count", 0), is_active=kwargs.get("is_active", True))


def test_percentage_discount_matches_requirement():
    code = make_redeem(discount_value="30")
    discount = redeem_service.calculate_discount(code, redeem_service.money("10000"))
    assert discount == redeem_service.money("3000")
    assert redeem_service.money("10000") - discount == redeem_service.money("7000")


def test_fixed_discount_cannot_make_price_negative():
    code = make_redeem(discount_type="FIXED", discount_value="99999")
    discount = redeem_service.calculate_discount(code, redeem_service.money("10000"))
    assert discount == redeem_service.money("10000")


def test_code_format_and_applicable_plan():
    code = make_redeem(applicable_plans=["pro"])
    assert code.code == "AYK-482913"
    assert redeem_service.applicable_to_plan(code, "pro")
    assert not redeem_service.applicable_to_plan(code, "free")


def test_validate_redeem_inactive_limit(db):
    user = User(username="redeem", email="redeem@example.com", password_hash="x", role="user", is_active=True, is_suspended=False)
    db.add(user)
    db.flush()
    code = make_redeem(max_uses=1, used_count=1)
    db.add(code)
    db.flush()
    try:
        redeem_service.validate_redeem_code(db, code.code, user.id, None, redeem_service.money("10000"))
    except ValueError as exc:
        assert "limit" in str(exc)
    else:
        raise AssertionError("expected ValueError")
