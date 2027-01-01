"""Check every P5 burst against the hand-worked timeline. No timing thresholds."""
import asyncio
import math
from project_checks import need
import cache_burst


async def check():
    # Each tuple is (A versions, waves with A reads at origin, waves with B reads).
    expected = {
        5: ([0, 0, None, None, 1, 1], {0, 2, 3, 4}, {0, 2}),
        6: ([0, 0, 0, None, 1, 1], {0, 3, 4}, {0, 3}),
        7: ([0, 0, 0, 0, 0, 1], {0, 5}, {0, 5}),
    }
    for n in (1, 4, 16):
        for ttl, (versions, a, b) in expected.items():
            for merge in (False, True):
                run = await cache_burst.run(n, ttl, merge)
                where = f"readers={n}, ttl={ttl}, merge={merge}"
                delays = []
                for i, (w, value) in enumerate(zip(run["waves"], versions, strict=True)):
                    size = n if i else 1
                    calls = dict(A=1 if merge else size) if i in a else {}
                    if i in b:
                        calls["B"] = 1
                    need(w["origin"] == calls, f"{where} wave={i} origin")
                    need(w["versions"] == (value,) * size + (7,), f"{where} wave={i} version")
                    need(len(w["ms"]) == size + 1, f"{where} wave={i} timings")
                    delays.extend(w["ms"])
                total = 2 + 5 * (n + 1)
                need(run["requests"] == total and run["failed"] == versions.count(None) * n, where)
                need(run["calls"] == len(b) + 1 + (len(a) - 1) * (1 if merge else n), where)
                need(run["violations"] == (2 * n if ttl == 7 else 0), where)
                need(all(math.isfinite(t) and t >= 0 for t in delays), where)
                need(run["p95_ms"] == sorted(delays)[total - total // 20 - 1], where)
    print("PASS P5: 18 scenarios, 108 waves, two rooms, expiry, failure, retry and p95")


if __name__ == "__main__":
    asyncio.run(check())
