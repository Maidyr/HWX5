from decimal import Decimal

import pytest
from sqlalchemy import text

from app.models import Order, User
from app.repositories import OrderRepository, UserRepository
from app.service import cancel_order, checkout_order, create_order

pytestmark = pytest.mark.integration


def test_create_order_persists_order_and_withdraws_balance(session):
    user = User(email="db@example.com", balance=Decimal("100.00"))
    session.add(user)
    session.flush()

    users = UserRepository(session)
    orders = OrderRepository(session)
    order = create_order(user.id, Decimal("30.00"), users, orders)
    session.flush()

    order_row = session.execute(
        text("SELECT user_id, amount, status FROM orders WHERE id = :order_id"),
        {"order_id": order.id},
    ).one()
    assert order_row.user_id == user.id
    assert order_row.amount == Decimal("30.00")
    assert order_row.status == "pending"

    balance = session.execute(
        text("SELECT balance FROM users WHERE id = :user_id"),
        {"user_id": user.id},
    ).scalar_one()
    assert balance == Decimal("70.00")


def test_create_order_with_insufficient_balance_does_not_change_db(session):
    user = User(email="poor@example.com", balance=Decimal("20.00"))
    session.add(user)
    session.flush()

    users = UserRepository(session)
    orders = OrderRepository(session)
    with pytest.raises(ValueError, match="Недостаточно средств"):
        create_order(user.id, Decimal("20.01"), users, orders)
    session.flush()

    balance = session.execute(
        text("SELECT balance FROM users WHERE id = :user_id"),
        {"user_id": user.id},
    ).scalar_one()
    orders_count = session.execute(
        text("SELECT count(*) FROM orders WHERE user_id = :user_id"),
        {"user_id": user.id},
    ).scalar_one()
    assert balance == Decimal("20.00")
    assert orders_count == 0


def test_cancel_order_unknown_keeps_external_transaction_alive(session):
    with pytest.raises(LookupError, match="Заказ не найден"):
        cancel_order(session, 999)

    assert session.get_bind().in_transaction()


def test_checkout_order_commit_keeps_external_transaction_alive(session):
    user = User(email="checkout@example.com", balance=Decimal("50.00"))
    session.add(user)
    session.flush()
    order = Order(user_id=user.id, amount=Decimal("10.00"), status="pending")
    session.add(order)
    session.flush()

    result = checkout_order(session, order.id)

    assert result.status == "paid"
    assert session.get_bind().in_transaction()
