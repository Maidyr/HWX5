# Асинхронный загрузчик URL

Домашнее задание «Асинхронность в Python». Один файл на одно задание.

| Файл | Задание |
| --- | --- |
| `task0_trap.py` | Задание 0, разминка «Почему не быстрее?» |
| `task1_sync_vs_async.py` | Задание 1, синхронно vs асинхронно |
| `task2_robust_fetch.py` | Задание 2, таймаут, ретраи, устойчивость к ошибкам |
| `task3_cpu_bound.py` | Задание 3 (*), вынос CPU-bound-вычислений |

Объяснения и замеры времени лежат в docstring в начале каждого файла.

## Запуск

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python task0_trap.py
```

На Linux и macOS активация: `source .venv/bin/activate`.
