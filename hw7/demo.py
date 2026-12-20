from decimal import Decimal

from app.db import SessionLocal
from app.repositories import UserRepository
from app.service import create_order


def main() -> None:
    with SessionLocal() as session:
        users = UserRepository(session)
        user = users.get_by_email("demo@example.com")
        if user is None:
            user = users.create_user("demo@example.com", Decimal("500.00"))
            session.commit()

        order = create_order(session, user.id, Decimal("150.00"))
        print(f"Пользователь: {user.email}, баланс: {user.balance}")
        print(f"Заказ: id={order.id}, сумма={order.amount}, статус={order.status}")


if __name__ == "__main__":
    main()
