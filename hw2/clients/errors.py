class NotFoundError(Exception):
    """Город или код валюты не найдены."""


class ServiceError(Exception):
    """Внешний сервис недоступен или вернул неожиданный ответ."""
