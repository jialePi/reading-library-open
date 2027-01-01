"""Compare tiny cases, then optionally time and trace large instances."""
import argparse
from itertools import permutations, product
from pathlib import Path
import platform
import runpy
from statistics import median
from time import perf_counter
import tracemalloc

HERE = Path(__file__).resolve().parent
REFERENCE = HERE / "reference.py"


def block_inputs():
    yield [2, -2, 2, 0, -2, 2], 2, 4, 0
    yield [0] * 6, 1, 6, 0
    for n in range(1, 6):
        for values in product([-1, 0, 1], repeat=n):
            for low in range(1, n + 1):
                for high in range(low, n + 1):
                    for goal in range(-2, 3):
                        yield list(values), low, high, goal


def ride_inputs():
    edges = [(0, 1, "r"), (1, 2, "b"), (2, 3, "r"), (3, 1, "b"), (1, 4, "r")]
    for s, t in [(0, 4), (1, 4), (0, 0), (4, 0)]:
        yield 5, edges, s, t
    yield 5, [*edges[:2], (2, 3, "b"), *edges[3:]], 0, 4
    arcs = [(u, v, c) for u, v in permutations(range(3), 2) for c in "rb"]
    for mask in range(1 << len(arcs)):
        edges = [arc for i, arc in enumerate(arcs) if mask & (1 << i)]
        for s, t in product(range(3), repeat=2):
            yield 3, edges, s, t


def roster_inputs(extra):
    for values in ([8, 7, 5, -2, 6, 6], [5, 8, 6], [-4, -3, -2]):
        yield (values, 2) if extra else (values,)
    for n in range(1, 7):
        for values in product([-1, 0, 3], repeat=n):
            yield (list(values), 2) if extra else (list(values),)


def verify(name, src, ref, inputs, example_count):
    slow = name + "_slow"
    count = 0
    for args in inputs:
        expected = ref[slow](*args)
        for key in [slow, name]:
            got = src[key](*args)
            if got != expected:
                raise SystemExit(f"{key}{args!r}: expected {expected!r}, got {got!r}")
        if count < example_count:
            print(f"{name}{args!r} -> {expected}")
        count += 1
    print(f"{name}: {example_count} examples and {count - example_count} exhaustive cases passed")


def measure(label, function, args, expected):
    times = []
    for _ in range(3):
        start = perf_counter()
        got = function(*args)
        times.append(perf_counter() - start)
        if got != expected:
            raise SystemExit(f"{label}: expected {expected}, got {got}")
    # Input construction and timing runs are deliberately outside tracing.
    tracemalloc.start()
    try:
        got = function(*args)
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    if got != expected:
        raise SystemExit(f"{label}: expected {expected}, got {got}")
    print(f"{label}: {got} | median {median(times) * 1000:.2f} ms | peak {peak} B ({peak / 2**20:.2f} MiB)")


def benchmark(only, src, extra):
    print(f"{platform.python_implementation()} {platform.python_version()}")
    if only in (None, "blocks"):
        n = 200_000
        measure("blocks/zeros", src["blocks"], ([0] * n, 1, n, 0), n * (n + 1) // 2)
        measure("blocks/ones", src["blocks"], ([1] * n, 1, n, 1), n)
    if only in (None, "rides"):
        n = 100_000
        edges = []
        for i in range(n - 1):
            color = "rb"[i % 2]
            edges.extend([(i, i + 1, color), (i + 1, i, color)])
        edges.extend([(n - 1, 0, "r"), (n - 1, 0, "b")])
        measure("rides/chain", src["rides"], (n, edges, 0, n - 1), n - 1)
    if only in (None, "roster"):
        n = 200_000
        args = ([1] * n, 2) if extra else ([1] * n,)
        measure("roster/ones", src["roster"], args, 100_001)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("file", type=Path, nargs="?", default=REFERENCE)
    parser.add_argument("--only", choices=["blocks", "rides", "roster"])
    parser.add_argument("--extra", action="store_true", help="roster: allow two adjacent pairs")
    parser.add_argument("--bench", action="store_true", help="also measure large inputs")
    args = parser.parse_args()
    src = runpy.run_path(str(args.file))
    ref = runpy.run_path(str(REFERENCE))
    if args.only in (None, "blocks"):
        verify("blocks", src, ref, block_inputs(), 2)
    if args.only in (None, "rides"):
        verify("rides", src, ref, ride_inputs(), 5)
    if args.only in (None, "roster"):
        verify("roster", src, ref, roster_inputs(args.extra), 3)
    if args.bench:
        benchmark(args.only, src, args.extra)
