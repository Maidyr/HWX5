from decimal import Decimal
from pathlib import Path

import pytest
from alembic.config import Config
from sqlalchemy import inspect, select, text
from sqlalchemy.orm import Session

from alembic import command
from app.models import User
from app.repositories import UserRepository
from app.service import create_order

from .conftest import reset_schema

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def alembic_config(engine):
    reset_schema(engine)
    config = Config()
    config.set_main_option("script_location", str(ROOT / "alembic"))
    config.set_main_option(
        "sqlalchemy.url",
        engine.url.render_as_string(hide_password=False).replace("%", "%%"),
    )
    yield config
    reset_schema(engine)


def test_initial_migration_creates_tables_with_constraints(alembic_config, engine):
    command.upgrade(alembic_config, "0001_initial")

    inspector = inspect(engine)
    assert set(inspector.get_table_names()) >= {"users", "orders"}

    user_columns = {column["name"] for column in inspector.get_columns("users")}
    order_columns = {column["name"] for column in inspector.get_columns("orders")}
    assert user_columns == {"id", "email", "balance"}
    assert order_columns == {"id", "user_id", "amount"}

    assert inspector.get_pk_constraint("users")["constrained_columns"] == ["id"]
    assert inspector.get_pk_constraint("orders")["constrained_columns"] == ["id"]
    foreign_keys = inspector.get_foreign_keys("orders")
    assert len(foreign_keys) == 1
    assert foreign_keys[0]["constrained_columns"] == ["user_id"]
    assert foreign_keys[0]["referred_table"] == "users"

    unique_constraints = inspector.get_unique_constraints("users")
    assert any(item["column_names"] == ["email"] for item in unique_constraints)
    check_constraints = inspector.get_check_constraints("orders")
    assert any("amount > 0" in item["sqltext"] for item in check_constraints)

    command.upgrade(alembic_config, "head")

    with Session(engine) as session:
        users = UserRepository(session)
        user = users.create_user("app@example.com", Decimal("50.00"))
        session.commit()
        order = create_order(session, user.id, Decimal("20.00"))

        saved_user = session.scalar(select(User).where(User.id == user.id))
        assert saved_user.balance == Decimal("30.00")
        assert order.status == "pending"


def test_status_migration_cycle_on_existing_orders(alembic_config, engine):
    command.upgrade(alembic_config, "0001_initial")

    with engine.begin() as connection:
        user_id = connection.execute(
            text(
                "INSERT INTO users (email, balance) "
                "VALUES ('existing@example.com', 100.00) RETURNING id"
            )
        ).scalar_one()
        order_id = connection.execute(
            text(
                "INSERT INTO orders (user_id, amount) "
                "VALUES (:user_id, 25.00) RETURNING id"
            ),
            {"user_id": user_id},
        ).scalar_one()

    command.upgrade(alembic_config, "head")

    with engine.connect() as connection:
        status = connection.execute(
            text("SELECT status FROM orders WHERE id = :order_id"),
            {"order_id": order_id},
        ).scalar_one()
        assert status == "pending"

        column = connection.execute(
            text(
                "SELECT is_nullable, column_default FROM information_schema.columns "
                "WHERE table_name = 'orders' AND column_name = 'status'"
            )
        ).one()
        assert column.is_nullable == "NO"
        assert "pending" in column.column_default

        # Меняем статус, чтобы наглядно показать потерю значения при downgrade.
        connection.execute(
            text("UPDATE orders SET status = 'paid' WHERE id = :order_id"),
            {"order_id": order_id},
        )
        connection.commit()

    command.downgrade(alembic_config, "0001_initial")

    inspector = inspect(engine)
    order_columns = {column["name"] for column in inspector.get_columns("orders")}
    assert "status" not in order_columns

    command.upgrade(alembic_config, "head")

    with engine.connect() as connection:
        status_after = connection.execute(
            text("SELECT status FROM orders WHERE id = :order_id"),
            {"order_id": order_id},
        ).scalar_one()
        assert status_after == "pending"
        rows_count = connection.execute(
            text("SELECT count(*) FROM orders")
        ).scalar_one()
        assert rows_count == 1
