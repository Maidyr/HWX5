from datetime import datetime
from enum import Enum
from functools import lru_cache

from fastapi import Depends, FastAPI, HTTPException, Query, Response, status
from pydantic import BaseModel, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class DrinkSize(str, Enum):
    """Размер напитка."""

    small = "small"
    medium = "medium"
    large = "large"


class OrderStatus(str, Enum):
    """Статус заказа."""

    pending = "pending"
    ready = "ready"
    completed = "completed"


class SortField(str, Enum):
    """Поле сортировки списка заказов."""

    created_at = "created_at"
    drink = "drink"


class Settings(BaseSettings):
    """Настройки приложения из переменных окружения и файла .env."""

    app_name: str = "Учёт заказов кофейни"
    default_page_size: int = 10
    max_page_size: int = 50

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


class OrderCreate(BaseModel):
    drink: str = Field(
        min_length=1,
        description="Название напитка из меню",
        examples=["Латте"],
    )
    size: DrinkSize = Field(
        description="Размер напитка",
        examples=["medium"],
    )
    quantity: int = Field(
        gt=0,
        description="Количество напитков",
        examples=[2],
    )
    customer_name: str | None = Field(
        default=None,
        description="Имя клиента",
        examples=["Ирина"],
    )

    @field_validator("drink")
    @classmethod
    def drink_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Название напитка не должно быть пустым")
        return value.strip()


class OrderUpdate(BaseModel):
    drink: str | None = Field(
        default=None,
        min_length=1,
        description="Название напитка из меню",
        examples=["Капучино"],
    )
    size: DrinkSize | None = Field(
        default=None,
        description="Размер напитка",
        examples=["large"],
    )
    quantity: int | None = Field(
        default=None,
        gt=0,
        description="Количество напитков",
        examples=[1],
    )
    customer_name: str | None = Field(
        default=None,
        description="Имя клиента",
        examples=["Ирина"],
    )
    status: OrderStatus | None = Field(
        default=None,
        description="Статус заказа",
        examples=["ready"],
    )

    @field_validator("drink")
    @classmethod
    def drink_not_blank(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("Название напитка не должно быть пустым")
        return value.strip() if value is not None else value


class Order(BaseModel):
    id: int = Field(description="Идентификатор заказа", examples=[1])
    drink: str = Field(description="Название напитка из меню", examples=["Латте"])
    size: DrinkSize = Field(description="Размер напитка", examples=["medium"])
    quantity: int = Field(description="Количество напитков", examples=[2])
    customer_name: str | None = Field(
        default=None,
        description="Имя клиента",
        examples=["Ирина"],
    )
    status: OrderStatus = Field(
        default=OrderStatus.pending,
        description="Статус заказа",
        examples=["pending"],
    )
    created_at: datetime = Field(
        default_factory=datetime.now,
        description="Метка времени создания заказа",
        examples=["2026-07-10T09:15:00"],
    )


app = FastAPI(
    title="Учёт заказов кофейни",
    description=(
        "Сервис учёта заказов для одной точки кофейни: бариста создаёт заказ, "
        "смотрит список, отмечает готовность и отменяет заказ. "
        "Данные хранятся в памяти приложения."
    ),
    version="1.0.0",
)

orders: dict[int, Order] = {}
next_order_id = 1


@app.get("/", tags=["Сервис"], summary="Приветствие сервиса")
def read_root(settings: Settings = Depends(get_settings)) -> dict[str, str]:
    return {"message": f"Добро пожаловать в сервис «{settings.app_name}»"}


@app.get("/info", tags=["Сервис"], summary="Информация о сервисе")
def read_info(settings: Settings = Depends(get_settings)) -> dict[str, str | int]:
    return {"name": settings.app_name, "orders_count": len(orders)}


@app.post(
    "/orders",
    response_model=Order,
    status_code=status.HTTP_201_CREATED,
    tags=["Заказы"],
    summary="Создать заказ",
)
def create_order(payload: OrderCreate) -> Order:
    global next_order_id
    order = Order(
        id=next_order_id,
        drink=payload.drink,
        size=payload.size,
        quantity=payload.quantity,
        customer_name=payload.customer_name,
        status=OrderStatus.pending,
        created_at=datetime.now(),
    )
    orders[order.id] = order
    next_order_id += 1
    return order


@app.get(
    "/orders",
    response_model=list[Order],
    tags=["Заказы"],
    summary="Список заказов",
)
def list_orders(
    settings: Settings = Depends(get_settings),
    order_status: OrderStatus | None = Query(
        default=None,
        alias="status",
        description="Фильтр по статусу заказа",
    ),
    limit: int | None = Query(
        default=None,
        ge=1,
        description="Сколько заказов вернуть",
    ),
    offset: int = Query(
        default=0,
        ge=0,
        description="Сколько заказов пропустить",
    ),
    sort_by: SortField = Query(
        default=SortField.created_at,
        description="Поле сортировки: created_at или drink",
    ),
) -> list[Order]:
    if limit is None:
        limit = settings.default_page_size
    if limit > settings.max_page_size:
        raise HTTPException(
            status_code=422,
            detail=f"limit не может быть больше {settings.max_page_size}",
        )

    result = list(orders.values())
    if order_status is not None:
        result = [order for order in result if order.status == order_status]
    if sort_by == SortField.drink:
        result.sort(key=lambda order: order.drink)
    else:
        result.sort(key=lambda order: order.created_at)
    return result[offset : offset + limit]


@app.get(
    "/orders/{order_id}",
    response_model=Order,
    tags=["Заказы"],
    summary="Получить заказ по идентификатору",
)
def get_order(order_id: int) -> Order:
    order = orders.get(order_id)
    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Заказ с id={order_id} не найден",
        )
    return order


@app.patch(
    "/orders/{order_id}",
    response_model=Order,
    tags=["Заказы"],
    summary="Частично обновить заказ",
)
def update_order(order_id: int, payload: OrderUpdate) -> Order:
    order = orders.get(order_id)
    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Заказ с id={order_id} не найден",
        )
    updated = order.model_copy(update=payload.model_dump(exclude_unset=True))
    orders[order_id] = updated
    return updated


@app.delete(
    "/orders/{order_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["Заказы"],
    summary="Отменить заказ",
)
def delete_order(order_id: int) -> Response:
    if order_id not in orders:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Заказ с id={order_id} не найден",
        )
    del orders[order_id]
    return Response(status_code=status.HTTP_204_NO_CONTENT)
