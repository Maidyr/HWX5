from clients.rates import get_rate
from clients.weather import get_weather
from processing.preprocessing import process_rate, process_weather


def build_city_summary(city, currency="USD"):
    """Собирает сводку по городу из погоды и курса валюты."""
    currency = currency.upper()
    weather = process_weather(get_weather(city))
    rates = process_rate(currency, get_rate(currency))
    return {"city": city, "weather": weather, "rates": rates}
