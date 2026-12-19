from clients.errors import NotFoundError, ServiceError
from clients.http import get_json

RATE_URL = "https://api.frankfurter.dev/v2/rate/{currency}/RUB"


def get_rate(currency):
    """Возвращает курс валюты к рублю (float)."""
    try:
        data = get_json(RATE_URL.format(currency=currency))
    except NotFoundError:
        raise NotFoundError(f"Код валюты не найден: {currency}")
    if not isinstance(data, dict):
        raise ServiceError("Неожиданный формат ответа с курсом")
    rate = data.get("rate")
    if not isinstance(rate, (int, float)):
        raise ServiceError("В ответе нет числового поля rate")
    return float(rate)
