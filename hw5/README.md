# Учёт заказов кофейни

Сервис учёта заказов на FastAPI. Данные хранятся в памяти процесса, база данных не используется.

## Установка и запуск

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
fastapi dev main.py
```

Документация Swagger: http://127.0.0.1:8000/docs

## Настройки

Берутся из `.env` через `pydantic-settings` и передаются в эндпоинты через `Depends`:

| Переменная | Значение по умолчанию | Назначение |
| --- | --- | --- |
| `APP_NAME` | `Учёт заказов кофейни` | Название сервиса в `/` и `/info` |
| `DEFAULT_PAGE_SIZE` | `10` | Размер страницы в `GET /orders` по умолчанию |
| `MAX_PAGE_SIZE` | `50` | Максимальный `limit` в `GET /orders` |

## Эндпоинты

| Метод | Путь | Описание |
| --- | --- | --- |
| `GET` | `/` | Приветствие сервиса |
| `GET` | `/info` | Название сервиса и количество заказов |
| `POST` | `/orders` | Создать заказ, ответ `201` |
| `GET` | `/orders` | Список заказов, фильтр `status`, пагинация `limit`/`offset`, сортировка `sort_by` |
| `GET` | `/orders/{order_id}` | Один заказ или `404` |
| `PATCH` | `/orders/{order_id}` | Частичное обновление или `404` |
| `DELETE` | `/orders/{order_id}` | Отмена заказа, ответ `204` без тела или `404` |

## Модели

- `OrderCreate`: `drink`, `size`, `quantity`, `customer_name`
- `OrderUpdate`: те же поля и `status`, все необязательные
- `Order`: `id`, `drink`, `size`, `quantity`, `customer_name`, `status`, `created_at`

`size` ограничен значениями `small`, `medium`, `large`, `status` - `pending`, `ready`, `completed`.
`created_at` проставляется на сервере при создании.

## Пример

```bash
curl -X POST http://127.0.0.1:8000/orders -H "Content-Type: application/json" -d '{"drink": "Латте", "size": "medium", "quantity": 2, "customer_name": "Ирина"}'
curl -X PATCH http://127.0.0.1:8000/orders/1 -H "Content-Type: application/json" -d '{"status": "ready"}'
```
