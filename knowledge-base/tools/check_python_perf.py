"""Correctness and illustrative timing only; timings are not speedup claims."""

from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from time import perf_counter


def square_sum(values):
    return sum(v * v for v in values)


def main():
    chunks = [tuple(range(i * 1000, (i + 1) * 1000)) for i in range(4)]
    started = perf_counter()
    serial = list(map(square_sum, chunks))
    t_serial = perf_counter() - started
    with ThreadPoolExecutor(max_workers=2) as pool:
        started = perf_counter()
        threaded = list(pool.map(square_sum, chunks))
        t_thread = perf_counter() - started
    with ProcessPoolExecutor(max_workers=2) as pool:
        started = perf_counter()
        processed = list(pool.map(square_sum, chunks))
        t_process = perf_counter() - started
    assert serial == threaded == processed
    assert sum(serial) == sum(x * x for x in range(4000))
    print("PY-PERF: equal results; one-run seconds serial/thread/process:",
          *(round(x, 6) for x in (t_serial, t_thread, t_process)))


if __name__ == "__main__":
    main()
