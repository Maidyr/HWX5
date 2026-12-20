from functools import lru_cache
from typing import Annotated, NamedTuple

from fastapi import Depends, HTTPException, Query

from .config import Settings, get_settings
from .repository import OrderRepository
from .service import OrderService

SettingsDep = Annotated[Settings, Depends(get_settings)]


@lru_cache
def get_repository() -> OrderRepository:
    return OrderRepository()


def get_service(repository: OrderRepository = Depends(get_repository)) -> OrderService:
    return OrderService(repository)


class Pagination(NamedTuple):
    limit: int
    offset: int


def pagination_params(
    settings: SettingsDep,
    limit: int | None = Query(default=None, ge=1, description="Сколько заказов вернуть"),
    offset: int = Query(default=0, ge=0, description="Сколько заказов пропустить"),
) -> Pagination:
    if limit is None:
        limit = settings.default_page_size
    if limit > settings.max_page_size:
        raise HTTPException(
            status_code=422,
            detail=f"limit не может быть больше {settings.max_page_size}",
        )
    return Pagination(limit=limit, offset=offset)


ServiceDep = Annotated[OrderService, Depends(get_service)]
PaginationDep = Annotated[Pagination, Depends(pagination_params)]
