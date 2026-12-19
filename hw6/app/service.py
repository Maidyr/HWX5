from .exceptions import OrderAlreadyCompletedError, OrderNotFoundError
from .repository import OrderRepository
from .schemas import Order, OrderCreate, OrderStatus, OrderUpdate, SortField


class OrderService:
    """Слой бизнес-логики: правила работы с заказами."""

    def __init__(self, repository: OrderRepository) -> None:
        self._repository = repository

    def create_order(self, data: OrderCreate) -> Order:
        order_id = max((order.id for order in self._repository.get_all()), default=0) + 1
        order = Order(
            id=order_id,
            drink=data.drink,
            size=data.size,
            quantity=data.quantity,
            customer_name=data.customer_name,
            status=OrderStatus.pending,
        )
        return self._repository.add(order)

    def get_order(self, order_id: int) -> Order:
        order = self._repository.get_by_id(order_id)
        if order is None:
            raise OrderNotFoundError(order_id)
        return order

    def list_orders(
        self,
        status: OrderStatus | None = None,
        sort_by: SortField = SortField.created_at,
        limit: int = 10,
        offset: int = 0,
    ) -> list[Order]:
        orders = self._repository.get_all()
        if status is not None:
            orders = [order for order in orders if order.status == status]
        if sort_by == SortField.drink:
            orders.sort(key=lambda order: order.drink)
        else:
            orders.sort(key=lambda order: order.created_at)
        return orders[offset : offset + limit]

    def count_orders(self) -> int:
        return len(self._repository.get_all())

    def update_order(self, order_id: int, data: OrderUpdate) -> Order:
        order = self._repository.get_by_id(order_id)
        if order is None:
            raise OrderNotFoundError(order_id)
        if order.status == OrderStatus.completed:
            raise OrderAlreadyCompletedError(order_id)
        updated = self._repository.update(order_id, data.model_dump(exclude_unset=True))
        if updated is None:
            raise OrderNotFoundError(order_id)
        return updated

    def delete_order(self, order_id: int) -> None:
        order = self._repository.get_by_id(order_id)
        if order is None:
            raise OrderNotFoundError(order_id)
        if order.status == OrderStatus.completed:
            raise OrderAlreadyCompletedError(order_id)
        self._repository.delete(order_id)
