"""P5: deploy a temporary loopback cache and measure concurrent reads during an outage."""
import argparse
import asyncio
from collections import Counter
import json
import math
import platform
from time import perf_counter_ns


class Cache:
    def __init__(self, ttl, merge):
        self.ttl, self.merge = ttl, merge
        self.entries = {}
        self.pending = {}

    async def read(self, key, now, fetch):
        if key in self.entries:
            loaded, version = self.entries[key]
            if now - loaded < self.ttl:
                return version

        async def refresh():
            try:
                value = await fetch(key)
                self.entries[key] = now, value
                return value
            finally:
                # An exception must not become a permanently cached failure.
                if self.merge:
                    del self.pending[key]

        if not self.merge:
            return await refresh()
        # No await between lookup and publication on this one event loop.
        if key not in self.pending:
            self.pending[key] = asyncio.create_task(refresh())
        return await asyncio.shield(self.pending[key])


async def request(port, room):
    start = perf_counter_ns()
    reader, writer = await asyncio.open_connection("127.0.0.1", port)
    try:
        writer.write(room.encode())
        await writer.drain()
        value = json.loads(await reader.readline())
        return value, (perf_counter_ns() - start) / 1_000_000
    finally:
        writer.close()
        await writer.wait_closed()


async def wave(cache, now, outage, readers):
    """Hold origin replies until every request in this wave has entered the cache."""
    rooms = "A" * readers + "B"
    arrived = 0
    ready = asyncio.Event()
    slots = asyncio.Semaphore(2)
    calls = Counter()

    async def origin(room):
        calls[room] += 1
        await ready.wait()
        async with slots:
            await asyncio.sleep(0.005)  # artificial service time per origin read
            if outage and room == "A":
                raise ConnectionError("A unavailable")
            return int(now >= 1) if room == "A" else 7

    async def handle(reader, writer):
        nonlocal arrived
        try:
            raw = await reader.read(1)
            if raw not in (b"A", b"B"):
                return
            arrived += 1
            if arrived == len(rooms):
                ready.set()
            try:
                value = await cache.read(raw.decode(), now, origin)
            except ConnectionError:
                value = None
            writer.write((json.dumps(value) + "\n").encode())
            await writer.drain()
        finally:
            writer.close()
            await writer.wait_closed()

    async with asyncio.timeout(10):
        async with await asyncio.start_server(handle, "127.0.0.1", 0) as server:
            port = server.sockets[0].getsockname()[1]
            replies = await asyncio.gather(*(request(port, room) for room in rooms))
    versions, ms = zip(*replies)
    # There is one write at t=1, only to A. After five seconds v0 violates P5.
    return dict(t=now, outage=outage, origin=dict(calls), versions=versions, ms=ms,
                violations=versions[:-1].count(0) if now >= 6 else 0)


def p95(samples):
    return sorted(samples)[math.ceil(0.95 * len(samples)) - 1]


async def run(readers, ttl, merge):
    cache = Cache(ttl, merge)
    schedule = [(0, False), (4, False), (5, True), (6, True), (6, False), (7, False)]
    waves = [await wave(cache, t, down, readers if t else 1) for t, down in schedule]
    latencies = [ms for w in waves for ms in w["ms"]]
    return dict(merge=merge, waves=waves, requests=len(latencies),
                calls=sum(sum(w["origin"].values()) for w in waves),
                failed=sum(w["versions"].count(None) for w in waves),
                violations=sum(w["violations"] for w in waves), p95_ms=p95(latencies))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--readers", type=int, choices=range(1, 17), default=4)
    parser.add_argument("--ttl", type=int, choices=(5, 6, 7), default=5)
    parser.add_argument("--json", action="store_true", help="include every request latency")
    args = parser.parse_args()
    runs = [asyncio.run(run(args.readers, args.ttl, merge)) for merge in (False, True)]
    env = f"{platform.system()} {platform.machine()} Python {platform.python_version()}"
    if args.json:
        print(json.dumps(dict(env=env, readers=args.readers, ttl=args.ttl, runs=runs)))
        return
    print(f"{env}   readers={args.readers} TTL={args.ttl}s")
    for r in runs:
        print("\n" + ("merged" if r["merge"] else "separate"))
        print("t  A_down  origin_A/B  versions(A..., B)  p95_ms")
        for w in r["waves"]:
            counts = "/".join(str(w["origin"].get(k, 0)) for k in "AB")
            values = " ".join("-" if v is None else str(v) for v in w["versions"])
            print(f"{w['t']}  {int(w['outage'])!s:7} {counts:11} {values:18} {p95(w['ms']):.3f}")
        print(f"origin={r['calls']} success={r['requests'] - r['failed']}/{r['requests']} "
              f"violations={r['violations']} p95_ms={r['p95_ms']:.3f}")


if __name__ == "__main__":
    main()
