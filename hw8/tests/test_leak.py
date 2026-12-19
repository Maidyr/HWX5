from decimal import Decimal

import pytest

from app.models import User
from app.service import create_order
from tests.conftest import FakeOrderRepository, FakeUserRepository

pytestmark = pytest.mark.unit

_shared_user: dict[str, User] = {}


def test_first_creates_shared_user():
    _shared_user["user"] = User(
        id=1,
        email="shared@example.com",
        balance=Decimal("100.00"),
    )
    assert _shared_user["user"].email == "shared@example.com"


def test_second_orders_with_shared_user():
    user = _shared_user["user"]
    users_repo = FakeUserRepository({user.id: user})
    orders_repo = FakeOrderRepository()

    order = create_order(user.id, Decimal("25.00"), users_repo, orders_repo)

    assert order.user_id == user.id
    assert order.status == "pending"
    assert user.balance == Decimal("75.00")
