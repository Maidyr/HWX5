"""
Задание 0. Разминка-ловушка «Почему не быстрее?»

Замеры (20 адресов picsum.photos, мой запуск):
    slow  (await в цикле):        8.03 s
    fixed (asyncio.gather):       1.33 s

Почему slow_main не дал ускорения:
await внутри цикла for ждёт ответ на каждый запрос до конца и только потом
переходит к следующему адресу. Следующая корутина даже не создана, пока не
закончилась предыдущая, поэтому event loop нечем занять во время ожидания.
Запросы идут строго по одному, и время складывается как в обычном цикле с requests.

Как починил:
сначала создаю все 20 корутин, затем запускаю их вместе через asyncio.gather.
Теперь все запросы уходят сразу, и event loop ждёт ответы одновременно.

Флаг follow_redirects=True нужен, потому что picsum отвечает редиректом 302,
а httpx по редиректам сам не ходит. Без флага мы бы скачивали короткие 302-ответы.
"""

import asyncio
import time

import httpx

URLS = [f"https://picsum.photos/seed/{i}/800/600" for i in range(20)]


def timed(label, fn, *args):
    """Запускает fn(*args) и печатает, сколько секунд она работала."""
    start = time.perf_counter()
    fn(*args)
    print(f"{label}: {time.perf_counter() - start:.2f}s")


async def fetch(client: httpx.AsyncClient, url: str) -> int:
    resp = await client.get(url)
    return resp.status_code


async def slow_main():
    async with httpx.AsyncClient(follow_redirects=True) as client:
        for url in URLS:
            await fetch(client, url)  # ловушка: ждём каждый запрос по очереди


async def fixed_main():
    async with httpx.AsyncClient(follow_redirects=True) as client:
        await asyncio.gather(*(fetch(client, url) for url in URLS))


if __name__ == "__main__":
    timed("slow ", lambda: asyncio.run(slow_main()))
    timed("fixed", lambda: asyncio.run(fixed_main()))
