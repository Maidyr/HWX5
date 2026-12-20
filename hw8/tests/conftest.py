import os
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db import Base
from app.models import Order, User


class FakeUserRepository:
    """Поддельный репозиторий пользователей для доменных тестов без базы."""

    def __init__(self, users: dict[int, User] | None = None) -> None:
        self.users = users if users is not None else {}

    def get_by_id(self, user_id: int) -> User | None:
        return self.users.get(user_id)

    def add(self, user: User) -> User:
        self.users[user.id] = user
        return user


class FakeOrderRepository:
    """Поддельный репозиторий заказов для доменных тестов без базы."""

    def __init__(self) -> None:
        self.orders: list[Order] = []

    def add(self, order: Order) -> Order:
        self.orders.append(order)
        return order


class FakeSession:
    """Минимальная замена Session для проверки checkout_order и cancel_order."""

    def __init__(self, orders: dict[int, Order] | None = None) -> None:
        self.orders = orders if orders is not None else {}
        self.commits = 0
        self.rollbacks = 0

    def get(self, model, order_id: int) -> Order | None:
        if model is not Order:
            raise TypeError("FakeSession умеет искать только Order")
        return self.orders.get(order_id)

    def commit(self) -> None:
        self.commits += 1

    def rollback(self) -> None:
        self.rollbacks += 1


@pytest.fixture(scope="session")
def database_url() -> str:
    url = os.getenv("TEST_DATABASE_URL")
    if not url:
        pytest.fail("Для интеграционных тестов задайте TEST_DATABASE_URL")
    return url


@pytest.fixture(scope="session")
def engine(database_url: str):
    engine = create_engine(database_url, pool_pre_ping=True)
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def session(engine):
    """Сессия на тест во внешней транзакции с savepoint для изоляции."""
    connection = engine.connect()
    outer_transaction = connection.begin()
    db_session = Session(
        bind=connection,
        join_transaction_mode="create_savepoint",
    )
    try:
        yield db_session
    finally:
        db_session.close()
        outer_transaction.rollback()
        connection.close()


@pytest.fixture
def user() -> User:
    return User(id=1, email="user@example.com", balance=Decimal("100.00"))


@pytest.fixture
def users_repo(user: User) -> FakeUserRepository:
    return FakeUserRepository({user.id: user})


@pytest.fixture
def orders_repo() -> FakeOrderRepository:
    return FakeOrderRepository()
