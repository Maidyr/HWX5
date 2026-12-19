from decimal import Decimal

from sqlalchemy.orm import Session

from .models import Order
from .repositories import OrderRepository, UserRepository


def create_order(
    user_id: int,
    amount: Decimal,
    users: UserRepository,
    orders: OrderRepository,
) -> Order:
    """Создать заказ, если сумма положительна и на балансе хватает денег."""
    if amount <= 0:
        raise ValueError("Сумма заказа должна быть положительной")

    user = users.get_by_id(user_id)
    if user is None:
        raise LookupError("Пользователь не найден")
    if user.balance < amount:
        raise ValueError("Недостаточно средств")

    user.balance -= amount
    order = Order(user_id=user.id, amount=amount, status="pending")
    orders.add(order)
    return order


def checkout_order(session: Session, order_id: int) -> Order:
    """Провести оплату заказа. Транзакцией управляет сама функция."""
    order = session.get(Order, order_id)
    if order is None:
        raise LookupError("Заказ не найден")
    order.status = "paid"
    session.commit()
    return order


def cancel_order(session: Session, order_id: int) -> Order:
    """Отменить заказ. При ошибке функция сама откатывает транзакцию."""
    order = session.get(Order, order_id)
    if order is None:
        session.rollback()
        raise LookupError("Заказ не найден")
    order.status = "cancelled"
    session.commit()
    return order
