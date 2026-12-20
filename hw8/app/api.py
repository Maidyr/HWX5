from decimal import Decimal
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from .db import SessionLocal
from .notifications import notify_user
from .repositories import OrderRepository, UserRepository
from .service import create_order

app = FastAPI(title="Сервис заказов", version="1.0.0")


class OrderCreate(BaseModel):
    user_id: int = Field(gt=0, description="Идентификатор пользователя")
    amount: Decimal = Field(
        gt=0,
        max_digits=12,
        decimal_places=2,
        description="Сумма заказа",
    )


class OrderRead(BaseModel):
    id: int
    user_id: int
    amount: Decimal
    status: str


def get_session():
    """Открыть сессию на запрос и владеть её транзакцией."""
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


@app.post(
    "/orders",
    response_model=OrderRead,
    status_code=status.HTTP_201_CREATED,
)
def post_order(
    payload: OrderCreate,
    session: Annotated[Session, Depends(get_session)],
) -> OrderRead:
    users = UserRepository(session)
    orders = OrderRepository(session)
    try:
        order = create_order(payload.user_id, payload.amount, users, orders)
    except LookupError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error

    session.flush()
    user = users.get_by_id(payload.user_id)
    notify_user(user.email, f"Заказ {order.id} оформлен на сумму {order.amount}")
    return OrderRead(
        id=order.id,
        user_id=order.user_id,
        amount=order.amount,
        status=order.status,
    )
