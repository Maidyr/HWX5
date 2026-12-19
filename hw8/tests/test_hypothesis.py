from decimal import Decimal

import pytest
from hypothesis import given, settings

from app.models import User
from app.service import create_order
from tests.conftest import FakeOrderRepository, FakeUserRepository
from tests.strategies import money

pytestmark = pytest.mark.unit


@settings(max_examples=100, deadline=None)
@given(amount=money)
def test_amount_above_balance_raises_and_keeps_state(amount):
    balance = amount - Decimal("0.01")
    user = User(id=1, email="hypothesis@example.com", balance=balance)
    users_repo = FakeUserRepository({user.id: user})
    orders_repo = FakeOrderRepository()

    with pytest.raises(ValueError) as error:
        create_order(user.id, amount, users_repo, orders_repo)

    assert str(error.value) == "Недостаточно средств"
    assert user.balance == balance
    assert orders_repo.orders == []
