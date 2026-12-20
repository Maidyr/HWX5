from fastapi import APIRouter, Query, Response, status

from ..dependencies import PaginationDep, ServiceDep
from ..schemas import Order, OrderCreate, OrderStatus, OrderUpdate, SortField

router = APIRouter(prefix="/orders", tags=["Заказы"])


@router.post("", response_model=Order, status_code=status.HTTP_201_CREATED, summary="Создать заказ")
def create_order(payload: OrderCreate, service: ServiceDep) -> Order:
    return service.create_order(payload)


@router.get("", response_model=list[Order], summary="Список заказов")
def list_orders(
    service: ServiceDep,
    pagination: PaginationDep,
    order_status: OrderStatus | None = Query(
        default=None,
        alias="status",
        description="Фильтр по статусу заказа",
    ),
    sort_by: SortField = Query(
        default=SortField.created_at,
        description="Поле сортировки: created_at или drink",
    ),
) -> list[Order]:
    return service.list_orders(
        status=order_status,
        sort_by=sort_by,
        limit=pagination.limit,
        offset=pagination.offset,
    )


@router.get("/{order_id}", response_model=Order, summary="Получить заказ по идентификатору")
def get_order(order_id: int, service: ServiceDep) -> Order:
    return service.get_order(order_id)


@router.patch("/{order_id}", response_model=Order, summary="Частично обновить заказ")
def update_order(order_id: int, payload: OrderUpdate, service: ServiceDep) -> Order:
    return service.update_order(order_id, payload)


@router.delete("/{order_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Отменить заказ")
def delete_order(order_id: int, service: ServiceDep) -> Response:
    service.delete_order(order_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
