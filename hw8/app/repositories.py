from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Order, User


class UserRepository:
    """Доступ к пользователям через переданную снаружи Session."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def get_by_id(self, user_id: int) -> User | None:
        return self.session.get(User, user_id)

    def get_by_email(self, email: str) -> User | None:
        return self.session.scalar(select(User).where(User.email == email))

    def add(self, user: User) -> User:
        self.session.add(user)
        return user


class OrderRepository:
    """Доступ к заказам через переданную снаружи Session."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, order: Order) -> Order:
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
