# ДЗ 8. Тестирование сервиса на pytest

Сервис заказов из урока 7 на FastAPI и PostgreSQL: модели `User` и `Order`, репозитории, доменная функция `create_order`, функции `checkout_order` и `cancel_order`, эндпоинт `POST /orders` и уведомление `notify_user`. Проект покрыт тестами на трёх уровнях: доменные тесты без базы, интеграционные тесты с настоящим PostgreSQL и тесты HTTP-контракта через `TestClient`.

## Запуск

Нужен PostgreSQL и две базы: рабочая и отдельная тестовая. SQLite не используется.

```bash
cd hw8
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

export DATABASE_URL='postgresql+psycopg://postgres:postgres@localhost:5432/hw8'
export TEST_DATABASE_URL='postgresql+psycopg://postgres:postgres@localhost:5432/hw8_test'
```

Команды проверки:

```bash
pytest
pytest -m "not integration"
pytest -n 4 -m "not integration"
pytest --cov=app.service --cov-report=term-missing
mutmut run
mutmut results
```

## Структура

```text
app/
  db.py             # Base, engine, SessionLocal
  models.py         # User, Order
  repositories.py   # UserRepository, OrderRepository
  service.py        # create_order, checkout_order, cancel_order
  notifications.py  # notify_user по HTTP
  api.py            # FastAPI, POST /orders, get_session
tests/
  conftest.py       # engine, session с savepoint, fake-репозитории, фикстуры
  test_domain.py    # доменные тесты create_order, checkout_order, cancel_order
  test_integration.py
  test_api.py
  test_leak.py
  test_hypothesis.py
  strategies.py
pyproject.toml      # pytest и mutmut
```

## Задание 1

### 1. Тестовый контур и маркеры

В `pyproject.toml` заданы `testpaths = ["tests"]`, `addopts = "-q --strict-markers"`, `pythonpath = ["."]`, `norecursedirs` и маркеры `unit` и `integration`. Доменным тестам и тесту Hypothesis проставлен `pytest.mark.unit`, тестам с базой и `TestClient` - `pytest.mark.integration`.

Быстрый прогон без базы:

```text
$ pytest -m "not integration"
14 passed, 7 deselected in 0.82s
```

### 2. Доменные тесты create_order

В `tests/test_domain.py` используются только `FakeUserRepository` и `FakeOrderRepository` из `tests/conftest.py`, без базы данных. Проверены:

- успешное создание заказа: баланс уменьшается на нужную сумму, заказ добавляется в репозиторий;
- сумма больше баланса: `ValueError` с текстом про недостаток средств;
- сумма равна нулю или отрицательна: `ValueError`;
- несуществующий пользователь: `LookupError`;
- в каждом негативном тесте после `pytest.raises` проверено, что баланс пользователя не изменился и список заказов пуст.

### 3. Параметризация границ

Успешные суммы описаны одним параметризованным тестом `test_create_order_with_allowed_amount_withdraws_and_adds_order`:

- обычная сумма `30.00`;
- сумма ровно равна балансу `100.00`;
- минимальная сумма `0.01`.

В `id` параметров видно, какой именно случай упал. Нулевая и отрицательная сумма тоже заданы через `@pytest.mark.parametrize`.

### 4. Фикстуры и conftest.py

В `tests/conftest.py` вынесены:

- `engine` со `scope="session"`: один раз создаёт схему через `Base.metadata.create_all()` и удаляет её через `drop_all()` в конце;
- `session`: на каждый тест открывает соединение, начинает внешнюю транзакцию, создаёт `Session` с `join_transaction_mode="create_savepoint"` и в `finally` откатывает внешнюю транзакцию и закрывает соединение;
- `user`: пользователь с известным балансом `100.00`;
- `users_repo`, `orders_repo`: fake-репозитории на каждый тест.

Изменяемое общее состояние не живёт в `session`-scope. Внешняя транзакция откатывает данные после каждого теста, поэтому повторный запуск не зависит от предыдущего.

### 5. Интеграционный тест на реальной базе

В `tests/test_integration.py` тест `test_create_order_persists_order_and_withdraws_balance` работает через `TEST_DATABASE_URL` с настоящим PostgreSQL. Он проверяет через SQL-запросы к таблицам `orders` и `users`, что заказ лежит в таблице, а баланс в таблице уменьшился. Дополнительно проверено, что при нехватке баланса в базе ничего не меняется.

`engine` создаёт схему один раз на сессию, `session` откатывает транзакцию после каждого теста. Полный прогон дважды подряд без пересоздания базы:

```text
$ pytest
21 passed in 1.23s
$ pytest
21 passed in 1.01s
```

### 6. Покрытие и его интерпретация

Команда `pytest --cov=app.service --cov-report=term-missing`:

```text
Name             Stmts   Miss  Cover   Missing
----------------------------------------------
app/service.py      31      0   100%
----------------------------------------------
TOTAL               31      0   100%
```

Непокрытых строк нет: все 31 инструкция модуля `app/service.py` выполнены тестами. Это значит, что пропущенных проверок ветвей в доменной логике не осталось: `create_order` покрыт доменными и интеграционными тестами, а `checkout_order` и `cancel_order` - доменными тестами на fake-сессии и интеграционным тестом ошибки `cancel_order`. Если бы строки были непокрыты, это означало бы либо пропущенную проверку ветки, либо недостижимый код; в этом модуле таких строк нет.

## Задание 2

### 1. Тесты эндпоинта POST /orders

В `tests/test_api.py` используется `TestClient`. Зависимость `get_session` подменяется через `app.dependency_overrides[get_session]` на тестовую сессию из `session`, а после теста подмена снимается через `app.dependency_overrides.pop(get_session, None)` в `finally`. Уведомление подменяется через `monkeypatch.setattr("app.api.notify_user", fake_notify_user)`, поэтому тест не ходит в сеть.

Проверены ответы:

- `201` и тело с `id`, `user_id`, `amount`, `status = "pending"`, плюс факт вызова уведомления без сети;
- `400` при нехватке баланса, тело `{"detail": "Недостаточно средств"}`, баланс не изменился, уведомление не отправлялось;
- `404` для несуществующего пользователя, тело `{"detail": "Пользователь не найден"}`, уведомление не отправлялось.

### 2. Изоляция при своей транзакции в тестируемом коде

Сначала была проверена наивная фикстура без `join_transaction_mode`. В ней `checkout_order` со своим `commit` проверку `assert session.get_bind().in_transaction()` прошёл. А `cancel_order` для несуществующего заказа вызывает `session.rollback()`, после чего та же проверка упала:

```text
E       assert False
E        +  where False = in_transaction()
...
SAWarning: transaction already deassociated from connection
  outer_transaction.rollback()
```

Почему так происходит: по умолчанию у `Session` режим `join_transaction_mode="conditional_savepoint"`. Если соединение уже находится в обычной транзакции без savepoint, этот режим переключается на `rollback_only`. В режиме `rollback_only` вызов `session.commit()` не коммитит внешнюю транзакцию и не трогает её, а вот `session.rollback()` пробрасывается во внешнюю транзакцию и отсоединяет её от соединения. Поэтому:

- `checkout_order` с `commit` наивную фикстуру не ломает;
- `cancel_order` с `rollback` ломает, потому что откатывает внешнюю транзакцию фикстуры;
- после этого teardown-откат внешней транзакции выдаёт `SAWarning: transaction already deassociated from connection`.

В рабочей фикстуре указано `join_transaction_mode="create_savepoint"`. Тогда `Session` создаёт savepoint внутри внешней транзакции. `rollback()` тестируемого кода откатывает только savepoint, внешняя транзакция остаётся живой, и `assert session.get_bind().in_transaction()` проходит. `commit` в тестируемом коде тоже не утекает в базу: он завершает только savepoint, а внешняя транзакция фикстуры потом откатывается.

Подготовленные до отката данные теряются в обоих режимах, это нормальное поведение отката. В наивной фикстуре ломается не сохранность подготовленных данных, а контроль фикстуры над внешней транзакцией, нужный для изоляции тестов.

### 3. Независимость тестов при параллельном прогоне

В исходном `tests/test_leak.py` второй тест брал пользователя из общего словаря `_shared_user`, который заполнял первый тест. Поэтому:

- запуск второго теста отдельно падал с `KeyError: 'user'`;
- весь файл подряд проходил, потому что первый тест случайно оставлял данные;
- `pytest -n 4 -m "not integration"` падал с `1 failed, 13 passed`, потому что xdist распределяет тесты по разным worker-процессам и второй тест оказывался без соседа с общим словарём.

Тест переписан: каждый тест сам готовит нужные данные. Первый использует вспомогательную функцию `make_user`, второй получает пользователя и fake-репозитории через фикстуры. После исправления:

```text
$ pytest tests/test_leak.py::test_order_creation_with_fixtures_prepares_own_user
1 passed in 0.25s

$ pytest -n 4 -m "not integration"
14 passed in 6.27s
```

### 4. Мутационное тестирование

В `[tool.mutmut]` в `pyproject.toml` указаны `source_paths = ["app/"]`, `only_mutate = ["app/service.py"]`, выбор тестов `tests/test_domain.py` и `-q`. Использовался `mutmut 3.10.0`.

Отчёт до добавления новых проверок:

```text
Всего мутантов: 56
Убито: 48
Выжило: 8

$ mutmut results
    app.service.x_create_order__mutmut_4: survived
    app.service.x_create_order__mutmut_5: survived
    app.service.x_create_order__mutmut_11: survived
    app.service.x_create_order__mutmut_16: survived
    app.service.x_checkout_order__mutmut_2: survived
    app.service.x_checkout_order__mutmut_8: survived
    app.service.x_cancel_order__mutmut_2: survived
    app.service.x_cancel_order__mutmut_8: survived
```

Что вскрыли эти мутанты:

- `x_create_order__mutmut_4`, `_5`, `_11`, `_16` меняли текст исключений (добавляли `XX` вокруг текста или делали первую букву строчной). Тесты использовали `pytest.raises(..., match=...)`, а `match` ищет подстроку, поэтому испорченный текст всё равно проходил. Дыра в проверке контракта ошибок, а не в логике условия. Добавлены точные проверки `str(error.value) == ...` для всех трёх ошибок `create_order`. Это закрыло все четыре мутанта, включая мутантов сообщений в проверках `amount <= 0` и `user.balance < amount`.
- `x_checkout_order__mutmut_2` и `x_cancel_order__mutmut_2` заменяли `session.get(Order, order_id)` на `session.get(None, order_id)`. Fake-сессия не проверяла модель и возвращала заказ. В `FakeSession.get` добавлена проверка `if model is not Order: raise TypeError(...)`, мутанты убиты.
- `x_checkout_order__mutmut_8` и `x_cancel_order__mutmut_8` портили текст `LookupError("Заказ не найден")`. Добавлена точная проверка текста ошибки, мутанты убиты.

Мутанты самих условий `amount <= 0` и `user.balance < amount` не выжили ещё до правок: их убивают параметризованные границы (ноль, отрицательная сумма, минимальная сумма `0.01`, сумма ровно равна балансу) и проверки состояния после отказа.

Отчёт после правок:

```text
Всего мутантов: 56
Убито: 56
Выжило: 0

$ mutmut results
(пустой вывод: все мутанты убиты)
```

Итог: `56/56` мутантов убиты, включая все 8 выживших из первого прогона.

### 5. Property-based тест на Hypothesis

В `tests/strategies.py` описана стратегия `money`: `places=2`, `min_value=Decimal("0.01")`, `max_value=Decimal("1000000.00")`, `allow_nan=False`, `allow_infinity=False`. Ограничения не ослаблялись.

В `tests/test_hypothesis.py` проверяется свойство: для любой суммы `amount` из стратегии при балансе `amount - 0.01` вызов `create_order` поднимает `ValueError` с текстом `Недостаточно средств`, баланс остаётся прежним, заказ не добавляется. Тест выполнил 100 примеров и прошёл. Контрпримеров Hypothesis не нашёл, правило и стратегия согласованы.

## Проверка

- `pytest`: 21 passed, повторный прогон без пересоздания базы тоже 21 passed.
- `pytest -m "not integration"`: 14 passed, 7 deselected, база не нужна.
- `pytest -n 4 -m "not integration"`: 14 passed.
- `pytest --cov=app.service --cov-report=term-missing`: 100%, 31 из 31 инструкций.
- `mutmut run`: 56 мутантов, 56 убито, 0 выжило.
- `ruff check .` и `ruff format --check .`: ошибок нет.
- Проверялось на Python 3.12.3 и PostgreSQL 16.2. Docker и testcontainers не использовались.
