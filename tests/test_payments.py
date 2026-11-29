from backend.models import Plan, User
from backend.services import payment_service


def make_db_entities(db):
    user = User(username="payer", email="payer@example.com", password_hash="x", role="user", is_active=True, is_suspended=False)
    plan = Plan(code="pro", name="PRO", price=10000, currency="IDR", is_active=True, is_public=True, features=[])
    db.add(user)
    db.add(plan)
    db.flush()
    return user, plan


def test_payment_requires_proof_before_mark_paid_and_approval(db):
    user, plan = make_db_entities(db)
    admin = User(username="admin", email="admin@example.com", password_hash="x", role="owner", is_active=True, is_suspended=False)
    db.add(admin)
    db.flush()
    payment = payment_service.create_payment(db, user, "pro", None)
    db.flush()
    assert payment.status == "PENDING"
    try:
        payment_service.mark_paid(db, payment, user)
    except Exception as exc:
        assert getattr(exc, "error_type", None) == "INVALID_STATE" or "proof" in str(exc).lower() or "status" in str(exc).lower()
    else:
        raise AssertionError("expected invalid state")
    assert payment.amount == 10000


def test_payment_amount_uses_plan_price_not_browser(db):
    user, plan = make_db_entities(db)
    payment = payment_service.create_payment(db, user, "pro", None)
    assert payment.amount == plan.price
    assert payment.order_number.startswith("AYK-PAY-")
