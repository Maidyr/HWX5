# ДЗ 7. SQLAlchemy и Alembic

Учебный проект сервиса заказов на PostgreSQL: ORM-модели `User` и `Order`, репозитории, сервис оформления заказа, две миграции Alembic, тесты транзакции, миграций и проблемы N+1.

## Запуск

Нужен PostgreSQL и переменная `DATABASE_URL`, например:

```bash
export DATABASE_URL='postgresql+psycopg://postgres:postgres@localhost:5432/hw7'
```

Установка и миграции:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
python demo.py
```

Пример вывода `demo.py`:

```text
INFO  [alembic.runtime.migration] Will assume transactional DDL.
INFO  [alembic.runtime.migration] Running upgrade  -> 0001_initial, Начальная схема users и orders
INFO  [alembic.runtime.migration] Running upgrade 0001_initial -> 0002_add_order_status, Добавить обязательный статус заказа
Пользователь: demo@example.com, баланс: 350.00
Заказ: id=1, сумма=150.00, статус=pending
```

Тесты идут в отдельную тестовую базу, её адрес задаётся в `TEST_DATABASE_URL`:

```bash
export TEST_DATABASE_URL='postgresql+psycopg://postgres:postgres@localhost:5432/hw7_test'
pytest
```

## Структура

```text
app/
  db.py            # Base, engine, SessionLocal, DATABASE_URL
  models.py        # User, Order, связи и ограничения
  repositories.py  # UserRepository, OrderRepository
  service.py       # create_order: проверки и граница транзакции
alembic/
  env.py           # импорт моделей до context.configure
  versions/0001_initial.py
  versions/0002_add_order_status.py
tests/
  conftest.py      # engine, очистка схемы, сессия
  test_service.py  # use case и откат при сбое
  test_migrations.py
  test_n_plus_one.py
demo.py            # создаёт пользователя и заказ через сервис
```

## Модели, репозитории и доступ к данным

`User`: `id` (PK), `email` (UNIQUE, NOT NULL), `balance` (`Numeric(12, 2)`, NOT NULL, `CHECK balance >= 0`). Связь `User.orders` и обратная `Order.user`.

`Order`: `id` (PK), `user_id` (FK на `users.id`, NOT NULL, индекс, `ON DELETE CASCADE`), `amount` (`Numeric(12, 2)`, NOT NULL, `CHECK amount > 0`), `status` (`String(20)`, NOT NULL, по умолчанию `pending`).

`UserRepository` получает готовую `Session` через конструктор и умеет `create_user`, `get_by_id`, `get_by_email`, `list_all`. `OrderRepository` так же получает `Session` и умеет `create_order`, `get_by_id`, `list_by_user`. Репозитории не создают сессии, не вызывают `commit()` и `rollback()`, не проверяют бизнес-правила.

Начальная миграция `0001_initial` создаёт таблицы `users` и `orders` с первичными ключами, внешним ключом, уникальностью email, check-ограничениями и индексом по `orders.user_id`. На пустой базе она применяется, затем `0002_add_order_status` добавляет статус, после чего `demo.py` создаёт пользователя и заказ.

## Статус заказа и миграции

В `alembic/env.py` модели импортируются до `context.configure`:

```python
from app import models  # noqa: F401
from app.db import Base

target_metadata = Base.metadata
```

Импорт важен: без него реестр `Base.metadata` к моменту сравнения может остаться пустым, даже если ссылка `target_metadata = Base.metadata` уже присвоена.

Миграция `0002_add_order_status`:

```python
def upgrade() -> None:
    op.add_column(
        "orders",
        sa.Column("status", sa.String(length=20), server_default="pending", nullable=False),
    )


def downgrade() -> None:
    op.drop_column("orders", "status")
```

`nullable=False` вместе с `server_default="pending"` позволяет добавить колонку в таблицу, где уже есть заказы: существующие строки получают `pending`.

Проверка цикла в `tests/test_migrations.py` на базе с существующим заказом:

1. `upgrade 0001_initial`, вставка пользователя и заказа.
2. `upgrade head`: у заказа `status = 'pending'`, колонка `NOT NULL`, default содержит `pending`.
3. `downgrade 0001_initial`: колонки `status` в `orders` нет.
4. `upgrade head`: заказ снова получает `pending`.

Тест дополнительно меняет статус на `paid` перед `downgrade`. После `downgrade` и повторного `upgrade` снова получается `pending`, а не `paid`. Это показывает, что `downgrade` удаляет колонку вместе со всеми значениями, а повторный `upgrade` заполняет их заново значением по умолчанию. Такой цикл не является обратимым восстановлением данных без потерь. Autogenerate тоже не придумывает миграцию данных: добавление `server_default` или ручное заполнение существующих строк нужно прописывать в миграции самому.

## Атомарное создание заказа

Граница unit of work находится в `app/service.py`, в функции `create_order(session, user_id, amount)`:

1. Проверить `amount > 0`, иначе `ValueError`.
2. Найти пользователя, иначе `LookupError`.
3. Проверить `user.balance >= amount`, иначе `ValueError`.
4. Уменьшить `user.balance`.
5. Создать `Order` со статусом `pending`.
6. Сделать один `session.commit()`. При любом исключении до коммита вызвать `session.rollback()` и пробросить ошибку.

Репозитории получают ту же сессию и только добавляют объекты в неё. Коммит и откат делает только use case.

Проверка сбоя между списанием и добавлением заказа: в `tests/test_service.py` метод `OrderRepository.create_order` подменяется функцией, которая поднимает `RuntimeError` после того, как баланс уже уменьшен в памяти. После исключения открывается новая `Session(engine)` и читает базу заново: баланс остался `100.00`, таблица `orders` пуста. Это подтверждает, что незакоммиченное списание откатилось.

## Исправление N+1

В `tests/test_n_plus_one.py` создаются 3 пользователя по 2 заказа. Для каждого варианта открывается свежая `Session`, а счётчик запросов (`before_cursor_execute`) создаётся заново перед замером.

Наивный вариант:

```python
users = session.scalars(select(User).order_by(User.id)).all()
for user in users:
    ...
    user.orders
```

Результат: 4 запроса при 3 пользователях, то есть 1 + N.

```text
1. SELECT users.id, users.email, users.balance FROM users ORDER BY users.id
2. SELECT orders.id, orders.user_id, orders.amount, orders.status FROM orders WHERE %(param_1)s::INTEGER = orders.user_id
3. SELECT orders.id, orders.user_id, orders.amount, orders.status FROM orders WHERE %(param_1)s::INTEGER = orders.user_id
4. SELECT orders.id, orders.user_id, orders.amount, orders.status FROM orders WHERE %(param_1)s::INTEGER = orders.user_id
```

Вариант с `selectinload(User.orders)`:

```python
users = session.scalars(
    select(User).options(selectinload(User.orders)).order_by(User.id)
).all()
```

Результат: 2 запроса, основной по `users` и один пакетный по `orders` с `IN`:

```text
1. SELECT users.id, users.email, users.balance FROM users ORDER BY users.id
2. SELECT orders.user_id, orders.id, orders.amount, orders.status FROM orders WHERE orders.user_id IN (%(primary_keys_1)s::INTEGER, %(primary_keys_2)s::INTEGER, %(primary_keys_3)s::INTEGER)
```

Оба варианта возвращают одинаковые данные. Тест проверяет количество запросов, наличие трёх запросов к `orders` в наивном варианте и `IN` в пакетном запросе.

## Дополнительная часть: диагностическое ревью

### Задание 1. Ошибка сессии и rollback

- Дефект: после ошибки `session.flush()` исключение ловится и только печатается, `rollback()` не вызывается. Сессия остаётся с прерванной транзакцией. Следующий `session.commit()` падает с `PendingRollbackError`.
- Нарушенный инвариант: после неудачной операции транзакция должна быть завершена откатом до продолжения работы в этой же единице работы.
- Последствие: пользователь и второй объект не сохраняются, работа с сессией ломается.
- Исправление: в `except` вызывать `session.rollback()`, а ошибку логировать или пробрасывать. Лучше использовать `with Session(engine) as session, session.begin():`, тогда откат делает контекстный менеджер.

Разница `rollback()` и `close()`: `rollback()` завершает неудачную транзакцию и возвращает сессию в рабочее состояние. `close()` завершает текущую единицу работы, освобождает ресурсы, по умолчанию откатывает незавершённую транзакцию и отсоединяет ORM-объекты. После `close()` сессию можно открыть снова: SQLAlchemy разрешает повторное использование. Но если нужно продолжить именно текущую единицу работы после ошибки, явно вызывают `rollback()` до следующей операции, а не полагаются на то, что `close()` незаметно всё починит.

Проверка: после ошибки `flush()` вызвать `rollback()`, добавить нового пользователя с другим email, сделать `commit()`, открыть новую сессию и убедиться, что второй пользователь сохранён, а неудачный не попал в базу. Можно сделать это тестом с дублирующимся email: `IntegrityError` на `flush()`, затем `rollback()`, затем успешная вставка.

### Задание 2. Атомарная транзакция

- Дефект: в `create_order` два `commit()`: первый сохраняет уменьшенный баланс до создания заказа, второй сохраняет заказ.
- Нарушенный инвариант: списание баланса и вставка заказа должны быть одной неделимой операцией.
- Последствие: если создание заказа упадёт после первого коммита, деньги списаны, а заказа нет. Баланс и заказы становятся несогласованными.
- Исправление: убрать первый `commit()`, выполнить оба изменения и сделать один `commit()` в конце. При исключении до коммита сделать один `rollback()`. Граница транзакции находится в use case.

Проверка: тест с намеренным исключением между списанием и добавлением заказа. После исключения открыть новую сессию и убедиться, что баланс прежний и заказа нет. Важно: одна транзакция не защищает от конкурентного перерасхода. Два параллельных запроса могут оба прочитать баланс 100, оба списать 80 и оба закоммитить. Для защиты от этого нужны блокировка строки (`SELECT ... FOR UPDATE`), сериализуемый уровень изоляции или условное обновление баланса с проверкой в SQL, а не только проверка в Python.

### Задание 3. Граница репозитория и unit of work

Дефекты и разбор по цепочке:

1. `OrderRepository.add()` вызывает `session.commit()`.
   - Инвариант: репозиторий только использует переданную сессию, не создаёт её, не делает `commit()` и `rollback()`; транзакцией владеет use case.
   - Последствие: баланс и заказ коммитятся внутри репозитория до окончания сценария, откатить их уже нельзя, несколько репозиториев не образуют одну транзакцию.
   - Исправление: убрать `commit()` из `add()`, оставить только `session.add(order)`.
   - Проверка: тест со сбоем после `add()` в новой сессии показывает отсутствие и списания, и заказа.
2. В конце `create_order` вызывается `session.rollback()`.
   - Инвариант: успешный сценарий завершается одним `commit()`, `rollback()` вызывается только при ошибке до коммита.
   - Последствие: после коммита в репозитории этот `rollback()` уже ничего не откатывает. Если коммит из репозитория убрать, то `rollback()` на успешном пути наоборот выбросит подготовленные изменения.
   - Исправление: `commit()` в конце use case, `rollback()` только в `except`.
   - Проверка: успешный заказ сохраняется в новой сессии, при сбое не сохраняется ничего.
3. Нет проверок пользователя, суммы и баланса.
   - Инвариант: сумма положительна, пользователь существует, баланса достаточно.
   - Последствие: при `user is None` будет `AttributeError` вместо `LookupError`; отрицательная сумма или нехватка баланса создают некорректный заказ и могут нарушить ограничение базы.
   - Исправление: проверки до изменения баланса, с понятными `ValueError` и `LookupError`.
   - Проверка: тесты на `amount <= 0`, отсутствующего пользователя и `balance < amount`.
4. Обе репозитория должны получать одну и ту же внедрённую `Session`.

### Задание 4. Ревью Alembic-миграции

- Дефект 1: `op.add_column("orders", sa.Column("status", sa.String(20), nullable=False))` без `server_default`. На таблице с существующими заказами PostgreSQL не знает, чем заполнить новую обязательную колонку, и миграция падает.
- Дефект 2: `downgrade()` удаляет `users.status`, хотя колонка находится в `orders`. Откат либо падает, либо удаляет не то.
- Дефект 3: в `env.py` только `target_metadata = Base.metadata`. Если модели не импортированы до `context.configure`, реестр метаданных может быть не заполнен, и autogenerate не увидит таблицы. Ссылка на метаданные не заменяет импорт моделей.
- Инвариант: миграция должна применяться на базе с данными, менять нужную таблицу и быть симметричной по структуре; metadata к моменту сравнения содержит все модели.
- Последствие: падение деплоя на существующих заказах, ошибка отката, пустой или неполный autogenerate.
- Исправление: добавить `server_default="pending"` (при необходимости потом отдельной миграцией убрать default), в `downgrade()` писать `op.drop_column("orders", "status")`, импортировать модели в `env.py` до `context.configure`.

Autogenerate является черновиком: он не умеет сам придумывать миграцию данных. Заполнение существующих строк `pending` нужно явно описать через `server_default` или ручной `UPDATE` в миграции. При `downgrade` колонка удаляется вместе со значениями статусов, поэтому повторный `upgrade` вернёт всем строкам только `pending`, а исходные значения потеряются.

Проверка: цепочка `upgrade` -> у существующего заказа `pending` -> изменить статус -> `downgrade` -> колонки нет -> `upgrade` -> снова `pending`. Это и делает `tests/test_migrations.py`.

### Задание 5. Проблема N+1

- Дефект: в цикле по пользователям обращение к `user.orders` лениво загружает заказы отдельным запросом на каждого пользователя.
- Нарушенный инвариант: число запросов для выборки списка не должно расти линейно от числа пользователей.
- Последствие: 1 запрос на пользователей и N запросов на заказы, лишние обращения к базе.
- Исправление: `select(User).options(selectinload(User.orders))`.
- Проверка: несколько пользователей, свежая `Session` на каждый вариант, сброс счётчика перед замером. Наивный вариант даёт 1 + N запросов (при 3 пользователях 4), SQL содержит отдельный `SELECT ... FROM orders` на каждого. `selectinload` даёт 2 запроса: основной по `users` и пакетный `SELECT ... FROM orders WHERE user_id IN (...)`. Счётчик и SQL-журнал приложены выше.

## Проверка

- `alembic upgrade head` на пустой базе и `python demo.py`: пользователь и заказ создаются.
- `pytest`: 10 тестов прошли, включая миграции, откат при сбое, ограничения и N+1.
- `ruff check .` и `ruff format --check .`: ошибок нет.
