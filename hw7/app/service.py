from decimal import Decimal

from sqlalchemy.orm import Session

from .models import Order
from .repositories import OrderRepository, UserRepository


def create_order(session: Session, user_id: int, amount: Decimal) -> Order:
    """Оформить заказ: проверить данные, списать баланс и создать заказ.

    Граница транзакции находится здесь: один commit на оба изменения и rollback
    при любой ошибке до коммита.
    """
    if amount <= 0:
        raise ValueError("Сумма заказа должна быть положительной")

    users = UserRepository(session)
    orders = OrderRepository(session)

    user = users.get_by_id(user_id)
    if user is None:
        raise LookupError("Пользователь не найден")
    if user.balance < amount:
        raise ValueError("Недостаточно средств")

    try:
        user.balance -= amount
        order = orders.create_order(user_id=user.id, amount=amount)
        session.commit()
    except Exception:
        session.rollback()
        raise
    return order
