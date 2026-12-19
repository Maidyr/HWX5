"""
Задание 3 (*). Вынос CPU-bound-вычислений

Что видно при запуске:
1. «В лоб»: heavy вызывается прямо в корутине. Пока идут вычисления, точки ticker
   не печатаются. Event loop заблокирован: он один поток и не может переключиться,
   пока обычная функция не вернёт управление.
2. Через ProcessPoolExecutor и run_in_executor: вычисления идут в отдельных
   процессах, а event loop свободен. Точки ticker продолжают печататься.

Замеры (20 ответов picsum.photos, мой запуск):
    в лоб:                      2.45 s (точки замерли)
    ProcessPoolExecutor:        0.95 s (точки бегут)

Важно: общее время в двух вариантах может почти совпасть. Цель выноса не ускорить
сами вычисления, а не блокировать event loop, чтобы остальные корутины
(в реальном сервере это другие клиенты) продолжали работать.

Почему процессы, а не потоки: для вычислений на Python потоки упираются в GIL
(в каждый момент байт-код исполняет только один поток), а у процессов свой
интерпретатор, и они считают параллельно на разных ядрах.
"""

import asyncio
import hashlib
import time
from concurrent.futures import ProcessPoolExecutor

import httpx

URLS = [f"https://picsum.photos/seed/{i}/800/600" for i in range(20)]


def heavy(body: bytes) -> str:
    # body * 1000 раздувает данные, чтобы хеш считался заметно долго
    return hashlib.sha256(body * 1000).hexdigest()


async def ticker():
    # «пульс» event loop: если точки перестали печататься, loop заблокирован
    while True:
        print(".", end="", flush=True)
        await asyncio.sleep(0.1)


async def fetch_body(client: httpx.AsyncClient, url: str) -> bytes:
    resp = await client.get(url)
    resp.raise_for_status()
    return resp.content


async def cpu_main():
    async with httpx.AsyncClient(follow_redirects=True) as client:
        bodies = await asyncio.gather(*(fetch_body(client, url) for url in URLS))
    print(f"Скачано ответов: {len(bodies)}")

    # 1. В лоб: heavy прямо в корутине
    print("\n1. В лоб (смотрим на точки):")
    pulse = asyncio.create_task(ticker())
    await asyncio.sleep(0.5)  # даём ticker побегать, чтобы точки были видны
    start = time.perf_counter()
    for body in bodies:
        heavy(body)  # блокирует event loop
    print(f"\nв лоб: {time.perf_counter() - start:.2f}s")
    await asyncio.sleep(0.5)  # после вычислений точки снова пошли
    pulse.cancel()

    # 2. Через процессы
    print("\n2. ProcessPoolExecutor (смотрим на точки):")
    pulse = asyncio.create_task(ticker())
    await asyncio.sleep(0.5)
    start = time.perf_counter()
    loop = asyncio.get_running_loop()
    with ProcessPoolExecutor() as pool:
        await asyncio.gather(*(loop.run_in_executor(pool, heavy, body) for body in bodies))
    print(f"\nProcessPoolExecutor: {time.perf_counter() - start:.2f}s")
    pulse.cancel()


if __name__ == "__main__":
    asyncio.run(cpu_main())
