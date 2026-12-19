from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field, field_validator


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
