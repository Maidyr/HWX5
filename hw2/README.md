# Сводка по городу

CLI-утилита: получает погоду (Open-Meteo) и курс валюты к рублю (Frankfurter),
применяет простые правила и печатает сводку.

## Установка

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

На Linux и macOS активация: `source .venv/bin/activate`.

## Запуск

```bash
python main.py --city Moscow
python main.py --city Moscow --currency EUR
python main.py --city Moscow --json
```

Пример вывода:

```
Город: Moscow
Погода: -3.2°C, clear sky
Тёплая одежда: да
USD→RUB: 92.15
Дорогой курс: нет
```

## Правила предобработки

- температура ниже 0: `warm_clothes: true`
- курс выше 100: `expensive: true`
- пустое описание погоды заменяется на «нет описания»

## Коды выхода

| Код | Значение |
| --- | --- |
| 0 | успех |
| 2 | ошибка аргументов |
| 3 | город или код валюты не найден |
| 4 | внешний сервис недоступен после повторов или вернул неожиданный ответ |

## Структура

- `clients/` только общение с внешними API (timeout 10 с, 2 повтора, разбор и проверка ответов)
- `processing/` правила и сборка сводки
- `main.py` аргументы, печать, коды выхода

## Тесты

```bash
python -m unittest discover -s tests
```

## Дополнительно

Флаг `--json` печатает сводку в формате JSON.
