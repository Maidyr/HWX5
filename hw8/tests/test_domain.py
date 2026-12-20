from decimal import Decimal

import pytest

from app.models import Order
from app.service import cancel_order, checkout_order, create_order
from tests.conftest import FakeSession

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    ("amount", "expected_balance"),
    [
        pytest.param(Decimal("30.00"), Decimal("70.00"), id="обычная сумма"),
        pytest.param(Decimal("100.00"), Decimal("0.00"), id="сумма равна балансу"),
        pytest.param(Decimal("0.01"), Decimal("99.99"), id="минимальная сумма 0.01"),
    ],
)
def test_create_order_with_allowed_amount_withdraws_and_adds_order(
    user,
    users_repo,
    orders_repo,
    amount,
    expected_balance,
):
    order = create_order(user.id, amount, users_repo, orders_repo)

    assert user.balance == expected_balance
    assert orders_repo.orders == [order]
    assert order.user_id == user.id
    assert order.amount == amount
    assert order.status == "pending"


def test_create_order_with_insufficient_balance_raises_and_keeps_state(
    user,
    users_repo,
    orders_repo,
):
    balance_before = user.balance

    with pytest.raises(ValueError) as error:
        create_order(user.id, Decimal("100.01"), users_repo, orders_repo)

    assert str(error.value) == "Недостаточно средств"
    assert user.balance == balance_before
    assert orders_repo.orders == []


@pytest.mark.parametrize(
    "amount",
    [
        pytest.param(Decimal("0.00"), id="ноль"),
        pytest.param(Decimal("-0.01"), id="отрицательная сумма"),
    ],
)
def test_create_order_with_non_positive_amount_raises_and_keeps_state(
    user,
    users_repo,
    orders_repo,
    amount,
):
    balance_before = user.balance

    with pytest.raises(ValueError) as error:
        create_order(user.id, amount, users_repo, orders_repo)

    assert str(error.value) == "Сумма заказа должна быть положительной"
    assert user.balance == balance_before
    assert orders_repo.orders == []


def test_create_order_for_unknown_user_raises_and_keeps_state(
    user,
    users_repo,
    orders_repo,
):
    balance_before = user.balance

    with pytest.raises(LookupError) as error:
        create_order(999, Decimal("10.00"), users_repo, orders_repo)

    assert str(error.value) == "Пользователь не найден"
    assert user.balance == balance_before
    assert orders_repo.orders == []


def test_checkout_order_marks_order_paid_and_commits():
    order = Order(id=1, user_id=1, amount=Decimal("10.00"), status="pending")
    session = FakeSession({order.id: order})

    result = checkout_order(session, order.id)

    assert result is order
    assert order.status == "paid"
    assert session.commits == 1
    assert session.rollbacks == 0


def test_checkout_order_for_unknown_order_raises_without_commit():
    session = FakeSession()

    with pytest.raises(LookupError) as error:
        checkout_order(session, 999)

    assert str(error.value) == "Заказ не найден"
    assert session.commits == 0
    assert session.rollbacks == 0


def test_cancel_order_marks_order_cancelled_and_commits():
    order = Order(id=1, user_id=1, amount=Decimal("10.00"), status="pending")
    session = FakeSession({order.id: order})

    result = cancel_order(session, order.id)

    assert result is order
    assert order.status == "cancelled"
    assert session.commits == 1
    assert session.rollbacks == 0


def test_cancel_order_for_unknown_order_rolls_back_and_raises():
    session = FakeSession()

    with pytest.raises(LookupError) as error:
        cancel_order(session, 999)

    assert str(error.value) == "Заказ не найден"
    assert session.commits == 0
    assert session.rollbacks == 1
