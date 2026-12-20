import time

import requests

from clients.errors import NotFoundError, ServiceError

TIMEOUT = 10  # секунд на один запрос
RETRIES = 2  # повторов после первой попытки
RETRY_STATUSES = (500, 502, 503, 504)
DEFAULT_DELAY = 1  # пауза между попытками, секунд
MAX_DELAY = 30


def get_retry_after(response):
    """Для 429 берём числовой Retry-After, иначе обычную паузу."""
    value = response.headers.get("Retry-After", "")
    if value.isdigit():
        return min(int(value), MAX_DELAY)
    return DEFAULT_DELAY


def parse_response(response):
    """Проверяет статус и превращает ответ в JSON."""
    if response.status_code in (404, 422):
        raise NotFoundError("Не найдено")
    if response.status_code != 200:
        raise ServiceError(f"Неожиданный статус: {response.status_code}")
    try:
        return response.json()
    except ValueError:
        raise ServiceError("Ответ сервиса не является JSON")


def get_json(url, params=None):
    """GET с timeout и повторами. Возвращает разобранный JSON."""
    attempts = RETRIES + 1
    for attempt in range(1, attempts + 1):
        delay = DEFAULT_DELAY
        try:
            response = requests.get(url, params=params, timeout=TIMEOUT)
        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError):
            response = None

        if response is not None:
            if response.status_code == 429:
                delay = get_retry_after(response)
            elif response.status_code not in RETRY_STATUSES:
                return parse_response(response)

        if attempt < attempts:
            time.sleep(delay)

    raise ServiceError("Внешний сервис недоступен после повторов")
