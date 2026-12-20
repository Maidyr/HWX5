from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.api import app, get_session
from app.models import User

pytestmark = pytest.mark.integration


@pytest.fixture
def api_client(session, monkeypatch):
    sent_messages: list[tuple[str, str]] = []

    def fake_notify_user(email: str, text: str) -> None:
        sent_messages.append((email, text))

    monkeypatch.setattr("app.api.notify_user", fake_notify_user)

    def override_get_session():
        yield session

    app.dependency_overrides[get_session] = override_get_session
    try:
        with TestClient(app) as client:
            yield client, sent_messages
    finally:
        app.dependency_overrides.pop(get_session, None)


def test_post_orders_returns_201_with_order_body(api_client, session):
    client, sent_messages = api_client
    user = User(email="api@example.com", balance=Decimal("100.00"))
    session.add(user)
    session.flush()

    response = client.post(
        "/orders",
        json={"user_id": user.id, "amount": "30.00"},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["id"] > 0
    assert body["user_id"] == user.id
    assert Decimal(str(body["amount"])) == Decimal("30.00")
    assert body["status"] == "pending"
    assert len(sent_messages) == 1
    assert sent_messages[0][0] == "api@example.com"

    balance = session.execute(
        text("SELECT balance FROM users WHERE id = :user_id"),
        {"user_id": user.id},
    ).scalar_one()
    assert balance == Decimal("70.00")


def test_post_orders_returns_400_for_insufficient_balance(api_client, session):
    client, sent_messages = api_client
    user = User(email="api-poor@example.com", balance=Decimal("10.00"))
    session.add(user)
    session.flush()

    response = client.post(
        "/orders",
        json={"user_id": user.id, "amount": "50.00"},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Недостаточно средств"
    assert sent_messages == []
    session.refresh(user)
    assert user.balance == Decimal("10.00")


def test_post_orders_returns_404_for_unknown_user(api_client, session):
    client, sent_messages = api_client

    response = client.post(
        "/orders",
        json={"user_id": 999, "amount": "10.00"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Пользователь не найден"
    assert sent_messages == []
