from decimal import Decimal

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Order, User
from app.repositories import OrderRepository, UserRepository
from app.service import create_order


def make_user(session, email="user@example.com", balance="100.00"):
    users = UserRepository(session)
    user = users.create_user(email, Decimal(balance))
    session.commit()
    return user


def test_create_order_withdraws_balance_and_creates_order(session):
    user = make_user(session)

    order = create_order(session, user.id, Decimal("30.00"))

    assert order.id is not None
    assert order.amount == Decimal("30.00")
    assert order.status == "pending"

    fresh = session.get(User, user.id)
    session.refresh(fresh)
    assert fresh.balance == Decimal("70.00")
    assert [o.id for o in fresh.orders] == [order.id]
    assert order.user.email == "user@example.com"


def test_failure_between_withdrawal_and_order_is_rolled_back(
    session, engine, monkeypatch
):
    user = make_user(session)

    def broken_create_order(*args, **kwargs):
        raise RuntimeError("Сбой между списанием и добавлением заказа")

    monkeypatch.setattr(OrderRepository, "create_order", broken_create_order)

    with pytest.raises(RuntimeError, match="Сбой"):
        create_order(session, user.id, Decimal("40.00"))

    with Session(engine) as fresh_session:
        fresh_user = fresh_session.get(User, user.id)
        orders_count = fresh_session.scalar(select(func.count()).select_from(Order))
        assert fresh_user.balance == Decimal("100.00")
        assert orders_count == 0


@pytest.mark.parametrize("amount", [Decimal("0.00"), Decimal("-0.01")])
def test_create_order_rejects_non_positive_amount(session, amount):
    user = make_user(session)

    with pytest.raises(ValueError, match="положительной"):
        create_order(session, user.id, amount)

    assert session.scalar(select(func.count()).select_from(Order)) == 0


def test_create_order_rejects_insufficient_balance(session, engine):
    user = make_user(session, balance="10.00")

    with pytest.raises(ValueError, match="Недостаточно средств"):
        create_order(session, user.id, Decimal("10.01"))

    with Session(engine) as fresh_session:
        fresh_user = fresh_session.get(User, user.id)
        assert fresh_user.balance == Decimal("10.00")
        assert fresh_session.scalar(select(func.count()).select_from(Order)) == 0


def test_create_order_rejects_unknown_user(session):
    with pytest.raises(LookupError, match="Пользователь не найден"):
        create_order(session, 999, Decimal("10.00"))

    assert session.scalar(select(func.count()).select_from(Order)) == 0


def test_user_and_order_relationships(session):
    user = make_user(session)
    order = create_order(session, user.id, Decimal("25.00"))

    fresh_order = session.get(Order, order.id)
    assert fresh_order.user.id == user.id
    fresh_user = session.get(User, user.id)
    assert fresh_user.orders == [fresh_order]
