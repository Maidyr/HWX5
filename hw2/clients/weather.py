from clients.errors import NotFoundError, ServiceError
from clients.http import get_json

GEO_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

# Коды погоды WMO, которые отдаёт Open-Meteo
WEATHER_CODES = {
    0: "clear sky",
    1: "mainly clear",
    2: "partly cloudy",
    3: "overcast",
    45: "fog",
    48: "fog",
    51: "light drizzle",
    53: "drizzle",
    55: "dense drizzle",
    61: "light rain",
    63: "rain",
    65: "heavy rain",
    71: "light snow",
    73: "snow",
    75: "heavy snow",
    80: "rain showers",
    81: "rain showers",
    82: "heavy rain showers",
    95: "thunderstorm",
}


def find_city(city):
    """Возвращает (широта, долгота) города."""
    data = get_json(GEO_URL, {"name": city, "count": 1})
    results = data.get("results") if isinstance(data, dict) else None
    if not results:
        raise NotFoundError(f"Город не найден: {city}")
    place = results[0]
    if "latitude" not in place or "longitude" not in place:
        raise ServiceError("В ответе геокодинга нет координат")
    return place["latitude"], place["longitude"]


def get_weather(city):
    """Возвращает {'temp_c': float, 'description': str}."""
    lat, lon = find_city(city)
    data = get_json(
        FORECAST_URL,
        {
            "latitude": lat,
            "longitude": lon,
            "current": "temperature_2m,weather_code",
        },
    )
    current = data.get("current") if isinstance(data, dict) else None
    if not isinstance(current, dict):
        raise ServiceError("В ответе прогноза нет блока current")
    temp = current.get("temperature_2m")
    if not isinstance(temp, (int, float)):
        raise ServiceError("В ответе прогноза нет температуры")
    code = current.get("weather_code")
    return {"temp_c": temp, "description": WEATHER_CODES.get(code, "")}
