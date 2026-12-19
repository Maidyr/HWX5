"""
Задание 2. Реальный I/O и обработка ошибок

Что сделано:
- таймаут 5 секунд на каждый запрос;
- 3 попытки на адрес, пауза между ними растёт: 1 с, затем 2 с (экспоненциальный backoff);
- один битый адрес не роняет остальные: gather работает с return_exceptions=True,
  а robust_main возвращает пару (список результатов, список ошибок).

Замеры (20 хороших адресов + 2 битых, мой запуск):
    robust_main целиком:        20.41 s
    успешных загрузок:          20 из 20
    ошибок:                     2 (no-such-site.invalid и httpbin.org/delay/10)

Почему так долго: адрес httpbin.org/delay/10 отвечает 10 секунд, поэтому все три
попытки упираются в таймаут: 5 + 1 + 5 + 2 + 5 = 18 секунд. Остальные адреса
к этому времени давно готовы, общее время определяет самый медленный адрес.
"""

import asyncio
import time

import httpx

URLS = [f"https://picsum.photos/seed/{i}/800/600" for i in range(20)]
BAD_URLS = [
    "https://no-such-site.invalid",  # домена нет, упадёт сразу
    "https://httpbin.org/delay/10",  # отвечает 10 секунд, сработает таймаут
]

TIMEOUT = 5
ATTEMPTS = 3


async def robust_fetch(client: httpx.AsyncClient, url: str) -> int:
    for attempt in range(ATTEMPTS):
        try:
            resp = await client.get(url, timeout=TIMEOUT)
            resp.raise_for_status()
            return resp.status_code
        except httpx.HTTPError:
            if attempt == ATTEMPTS - 1:
                raise  # попытки закончились, отдаём ошибку наверх
            await asyncio.sleep(2**attempt)  # 1 с, потом 2 с


async def robust_main():
    urls = URLS + BAD_URLS
    async with httpx.AsyncClient(follow_redirects=True) as client:
        outcomes = await asyncio.gather(
            *(robust_fetch(client, url) for url in urls),
            return_exceptions=True,  # ошибка одной задачи не ломает остальные
        )

    results = []
    errors = []
    for url, outcome in zip(urls, outcomes):
        if isinstance(outcome, Exception):
            errors.append((url, repr(outcome)))
        else:
            results.append((url, outcome))
    return results, errors


if __name__ == "__main__":
    start = time.perf_counter()
    results, errors = asyncio.run(robust_main())
    print(f"Успешно: {len(results)}, ошибок: {len(errors)}")
    for url, error in errors:
        print(f"  {url}: {error}")
    print(f"robust_main: {time.perf_counter() - start:.2f}s")
