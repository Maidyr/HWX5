from contextlib import contextmanager
from decimal import Decimal

from sqlalchemy import event, select
from sqlalchemy.orm import Session, selectinload

from app.models import User
from app.repositories import UserRepository
from app.service import create_order


@contextmanager
def query_counter(engine):
    statements: list[str] = []

    def before_cursor_execute(
        connection,
        cursor,
        statement,
        parameters,
        context,
        executemany,
    ):
        statements.append(statement)

    event.listen(engine, "before_cursor_execute", before_cursor_execute)
    try:
        yield statements
    finally:
        event.remove(engine, "before_cursor_execute", before_cursor_execute)


def seed_users_with_orders(engine, users_count: int = 3, orders_per_user: int = 2):
    with Session(engine) as session:
        users = UserRepository(session)
        for index in range(users_count):
            user = users.create_user(
                f"user{index}@example.com",
                Decimal("100.00"),
            )
            session.commit()
            for order_index in range(orders_per_user):
                create_order(
                    session,
                    user.id,
                    Decimal("10.00") + Decimal(order_index),
                )


def test_selectinload_removes_n_plus_one(engine, schema):
    seed_users_with_orders(engine, users_count=3, orders_per_user=2)

    with (
        Session(engine) as naive_session,
        query_counter(engine) as naive_statements,
    ):
        naive_users = naive_session.scalars(select(User).order_by(User.id)).all()
        naive_result = [
            (user.email, [order.amount for order in user.orders])
            for user in naive_users
        ]

    with (
        Session(engine) as eager_session,
        query_counter(engine) as eager_statements,
    ):
        eager_users = eager_session.scalars(
            select(User).options(selectinload(User.orders)).order_by(User.id)
        ).all()
        eager_result = [
            (user.email, [order.amount for order in user.orders])
            for user in eager_users
        ]

    assert naive_result == eager_result
    assert len(naive_result) == 3
    assert len(naive_statements) == 1 + 3
    assert len(eager_statements) == 2
    assert sum("FROM orders" in statement for statement in naive_statements) == 3
    assert any(
        "IN (" in statement or "IN(" in statement for statement in eager_statements[1:]
    )

    print(f"\nНаивный вариант: {len(naive_statements)} запросов (1 + N)")
    for number, statement in enumerate(naive_statements, start=1):
        print(f"{number}. {' '.join(statement.split())}")
    print(f"selectinload: {len(eager_statements)} запроса (основной + один IN)")
    for number, statement in enumerate(eager_statements, start=1):
        print(f"{number}. {' '.join(statement.split())}")
