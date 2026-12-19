# Учёт заказов кофейни: сервисный слой

Сервис заказов на FastAPI, разложенный по слоям: `routers` - HTTP, `service` - бизнес-логика, `repository` - данные в памяти.

## Запуск

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
fastapi dev app/main.py
```

Документация: http://127.0.0.1:8000/docs

## Структура

```
app/
  main.py          # FastAPI, обработчики ошибок, GET / и GET /info
  config.py        # Settings и get_settings с lru_cache
  exceptions.py    # OrderNotFoundError, OrderAlreadyCompletedError
  dependencies.py  # get_repository, get_service, ServiceDep, SettingsDep, PaginationDep
  schemas.py       # DrinkSize, OrderStatus, OrderCreate, OrderUpdate, Order
  repository.py    # OrderRepository, хранит список заказов
  service.py       # OrderService, бизнес-правила
  routers/
    orders.py      # эндпоинты /orders
```

## Правила

- Нельзя изменить (`PATCH`) или отменить (`DELETE`) заказ в статусе `completed`.
- Несуществующий заказ: `404`, тело `{"detail": "Заказ с id=... не найден"}`.
- Уже выполненный заказ: `409`, тело `{"detail": "Заказ ... уже выполнен и не может быть изменён"}`.
- Ошибки обрабатываются в `main.py` через `@app.exception_handler`, сервис про FastAPI ничего не знает.

## Настройки

| Переменная | По умолчанию | Назначение |
| --- | --- | --- |
| `APP_NAME` | `Учёт заказов кофейни` | Название сервиса |
| `DEFAULT_PAGE_SIZE` | `10` | Размер страницы по умолчанию |
| `MAX_PAGE_SIZE` | `50` | Максимальный `limit` |

## Эндпоинты

| Метод | Путь | Описание |
| --- | --- | --- |
| `POST` | `/orders` | Создать заказ, `201` |
| `GET` | `/orders` | Список, фильтр `status`, `limit`, `offset`, `sort_by` |
| `GET` | `/orders/{order_id}` | Заказ по id |
| `PATCH` | `/orders/{order_id}` | Частичное обновление |
| `DELETE` | `/orders/{order_id}` | Отмена, `204` без тела |
| `GET` | `/` | Приветствие |
| `GET` | `/info` | Название сервиса и число заказов |

## Проверка идеи слоёв без HTTP

```python
from app.repository import OrderRepository
from app.service import OrderService
from app.schemas import OrderCreate

service = OrderService(OrderRepository())
order = service.create_order(OrderCreate(drink="Латте", size="medium", quantity=1))
print(order)
```
