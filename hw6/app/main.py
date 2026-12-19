from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from .dependencies import ServiceDep, SettingsDep
from .exceptions import OrderAlreadyCompletedError, OrderNotFoundError
from .routers import orders

app = FastAPI(
    title="Учёт заказов кофейни",
    description=(
        "Сервис учёта заказов для одной точки кофейни: бариста создаёт заказ, "
        "смотрит список, отмечает готовность и отменяет заказ. "
        "Данные хранятся в памяти приложения."
    ),
    version="1.0.0",
)

app.include_router(orders.router)


@app.exception_handler(OrderNotFoundError)
async def order_not_found_handler(request: Request, exc: OrderNotFoundError) -> JSONResponse:
    return JSONResponse(
        status_code=404,
        content={"detail": f"Заказ с id={exc.order_id} не найден"},
    )


@app.exception_handler(OrderAlreadyCompletedError)
async def order_already_completed_handler(
    request: Request,
    exc: OrderAlreadyCompletedError,
) -> JSONResponse:
    return JSONResponse(
        status_code=409,
        content={"detail": f"Заказ {exc.order_id} уже выполнен и не может быть изменён"},
    )


@app.get("/", tags=["Сервис"], summary="Приветствие сервиса")
def read_root(settings: SettingsDep) -> dict[str, str]:
    return {"message": f"Добро пожаловать в сервис «{settings.app_name}»"}


@app.get("/info", tags=["Сервис"], summary="Информация о сервисе")
def read_info(settings: SettingsDep, service: ServiceDep) -> dict[str, str | int]:
    return {"name": settings.app_name, "orders_count": service.count_orders()}
