# Саморевью контракта по финальному чеклисту

Проверка по чеклисту со слайдов 31-35. Файл `openapi.yaml` проверен валидатором
`openapi-spec-validator`, ошибок нет.

## Ресурсы и URL

| Пункт | Результат | Где смотреть |
| --- | --- | --- |
| Path: существительные, множественное число, kebab-case | Да | `/books`, `/readers`, `/loans` |
| Нет глагольных URL, кроме осознанных действий | Да | единственное действие `/loans/{loan_id}/return` |
| id ресурса в path, фильтры в query | Да | `/books/{book_id}`, `?status=overdue` |
| Версия API указана в servers | Да | `servers: .../v1` |

## Методы и коды

| Пункт | Результат | Где смотреть |
| --- | --- | --- |
| POST создания возвращает 201 и Location | Да | `createBook`, `createReader`, `createLoan` |
| DELETE возвращает 204 без тела | Да | `deleteBook`, `deleteReader` |
| Пустой список это 200, не 404 | Да | описание `listBooks`, `listReaders`, `listLoans` |
| Бизнес-конфликт это 409, ошибка валидации это 422 | Да | `Conflict`, `Unprocessable` |

## Ошибки и списки

| Пункт | Результат | Где смотреть |
| --- | --- | --- |
| Все ошибки используют один ErrorResponse | Да | `components/schemas/ErrorResponse` |
| Для 422 есть example с details | Да | `responses/Unprocessable`, пример `validation` |
| На коллекциях есть фильтры, сортировка и пагинация | Да | параметры `listBooks`, `listReaders`, `listLoans` |
| limit имеет default и maximum | Да | `parameters/Limit`: default 20, maximum 100 |

## Документация

| Пункт | Результат | Где смотреть |
| --- | --- | --- |
| У операций есть summary, description, tags | Да | все операции имеют tags и summary, правила описаны в description |
| Есть examples успеха и типичной ошибки | Да | `BookCreateRequest`, `LoanResponse`, три примера в `Unprocessable` |
| Общие схемы подключены через $ref | Да | схемы, параметры и ответы вынесены в `components` |
| Файл OpenAPI валидируется без ошибок | Да | `openapi-spec-validator` |

## Что можно улучшить

- Добавить PATCH для частичного обновления книги и читателя.
- Добавить авторизацию (Bearer JWT через securitySchemes) и ответы 401 и 403.
- Для списков можно перейти на курсорную пагинацию, если данных станет много.
