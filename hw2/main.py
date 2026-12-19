import argparse
import json
import sys

from clients.errors import NotFoundError, ServiceError
from processing.service import build_city_summary


def yes_no(flag):
    return "да" if flag else "нет"


def print_summary(summary):
    weather = summary["weather"]
    rates = summary["rates"]
    print(f"Город: {summary['city']}")
    print(f"Погода: {weather['temp_c']}°C, {weather['description']}")
    print(f"Тёплая одежда: {yes_no(weather['warm_clothes'])}")
    print(f"{rates['currency']}→RUB: {rates['rate_to_rub']}")
    print(f"Дорогой курс: {yes_no(rates['expensive'])}")


def main():
    parser = argparse.ArgumentParser(description="Сводка по городу")
    parser.add_argument("--city", required=True, help="Название города")
    parser.add_argument("--currency", default="USD", help="Код валюты, по умолчанию USD")
    parser.add_argument("--json", action="store_true", help="Вывести результат в JSON")
    args = parser.parse_args()  # при ошибке аргументов сам выходит с кодом 2

    try:
        summary = build_city_summary(args.city, args.currency)
    except NotFoundError as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return 3
    except ServiceError as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return 4

    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        print_summary(summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
