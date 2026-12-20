from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Order, User


class UserRepository:
    """Доступ к пользователям. Сессия передаётся снаружи готовая."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def create_user(self, email: str, balance: Decimal = Decimal("0.00")) -> User:
        user = User(email=email, balance=balance)
        self.session.add(user)
        return user

    def get_by_id(self, user_id: int) -> User | None:
        return self.session.get(User, user_id)

    def get_by_email(self, email: str) -> User | None:
        return self.session.scalar(select(User).where(User.email == email))

    def list_all(self) -> list[User]:
        return list(self.session.scalars(select(User).order_by(User.id)))


class OrderRepository:
    """Доступ к заказам. Репозиторий не управляет транзакцией."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def create_order(
        self,
        user_id: int,
        amount: Decimal,
        status: str = "pending",
    ) -> Order:
        order = Order(user_id=user_id, amount=amount, status=status)
        self.session.add(order)
        return order

    def get_by_id(self, order_id: int) -> Order | None:
        return self.session.get(Order, order_id)

    def list_by_user(self, user_id: int) -> list[Order]:
        return list(
            self.session.scalars(
                select(Order).where(Order.user_id == user_id).order_by(Order.id)
            )
        )
