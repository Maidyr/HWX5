from decimal import Decimal

import pytest

from app.models import User
from app.service import create_order

pytestmark = pytest.mark.unit


def make_user() -> User:
    return User(
        id=1,
        email="shared@example.com",
        balance=Decimal("100.00"),
    )


def test_user_model_has_expected_fields():
    user = make_user()

    assert user.email == "shared@example.com"
    assert user.balance == Decimal("100.00")


def test_order_creation_with_fixtures_prepares_own_user(user, users_repo, orders_repo):
    order = create_order(user.id, Decimal("25.00"), users_repo, orders_repo)

    assert order.user_id == user.id
    assert order.status == "pending"
    assert user.balance == Decimal("75.00")
