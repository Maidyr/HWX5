COLD_LIMIT = 0  # ниже этой температуры нужна тёплая одежда
EXPENSIVE_LIMIT = 100  # курс выше этого значения считаем дорогим


def process_weather(weather):
    """Добавляет флаг warm_clothes и подставляет описание по умолчанию."""
    result = dict(weather)
    result["warm_clothes"] = result["temp_c"] < COLD_LIMIT
    if not result.get("description"):
        result["description"] = "нет описания"
    return result


def process_rate(currency, rate):
    """Собирает блок курса и добавляет флаг expensive."""
    return {
        "currency": currency,
        "rate_to_rub": rate,
        "expensive": rate > EXPENSIVE_LIMIT,
    }
