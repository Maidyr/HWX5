from .schemas import Order


class OrderRepository:
    """Слой данных: хранит заказы в памяти и ничего не знает о бизнес-правилах."""

    def __init__(self) -> None:
        self._orders: list[Order] = []

    def get_all(self) -> list[Order]:
        return list(self._orders)

    def get_by_id(self, order_id: int) -> Order | None:
        for order in self._orders:
            if order.id == order_id:
                return order
        return None

    def add(self, order: Order) -> Order:
        self._orders.append(order)
        return order

    def update(self, order_id: int, update_data: dict) -> Order | None:
        order = self.get_by_id(order_id)
        if order is None:
            return None
        updated = order.model_copy(update=update_data)
        index = self._orders.index(order)
        self._orders[index] = updated
        return updated

    def delete(self, order_id: int) -> bool:
        order = self.get_by_id(order_id)
        if order is None:
            return False
        self._orders.remove(order)
        return True
