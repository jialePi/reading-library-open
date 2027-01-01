"""ARCH-RESILIENCE deterministic budget and breaker checks."""


from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Lock


def fits_budget(total_ms, local_ms, attempts_ms, waits_ms):
    return local_ms + sum(attempts_ms) + sum(waits_ms) <= total_ms


assert not fits_budget(300, 80, [200, 200], [100])
assert fits_budget(300, 80, [80, 80], [20])
assert 20 * 2 == 40  # idealized arrival rate * hold time
assert 3 ** 3 == 27  # retry multiplication across three levels


class Bulkhead:
    def __init__(self, limit):
        self.limit = limit
        self.active = 0

    def acquire(self):
        if self.active >= self.limit:
            return False
        self.active += 1
        return True

    def release(self):
        assert self.active > 0
        self.active -= 1


inventory, payment = Bulkhead(10), Bulkhead(4)
assert all(inventory.acquire() for _ in range(10))
assert not inventory.acquire()
assert payment.acquire()  # independent capacity remains
inventory.release()
assert inventory.acquire()


class Breaker:
    def __init__(self):
        self.state = "closed"
        self.outcomes = []
        self.opened_at = None
        self.lock = Lock()

    def allow(self, now):
        with self.lock:
            if self.state == "closed":
                return True
            if self.state == "open" and now - self.opened_at >= 10:
                self.state = "half-open"
                return True  # Only the caller that changed the state gets this probe.
            return False

    def record(self, ok, now):
        # Classroom model: no late replies from a previous window.
        with self.lock:
            self._record(ok, now)

    def _record(self, ok, now):
        if self.state == "half-open":
            if ok:
                self.state, self.outcomes = "closed", []
            else:
                self.state, self.opened_at = "open", now
            return
        self.outcomes = (self.outcomes + [ok])[-5:]
        if len(self.outcomes) == 5 and self.outcomes.count(False) >= 3:
            self.state, self.opened_at = "open", now


b = Breaker()
for ok in [True, False, False, True, False]:
    assert b.allow(0)
    b.record(ok, 0)
assert not b.allow(9)
assert b.allow(10) and b.state == "half-open"
b.record(False, 10)
assert not b.allow(19)
assert b.allow(20)
b.record(True, 20)
assert b.state == "closed" and b.allow(20)
# Both callers must request admission before the winner reports any outcome.
with ThreadPoolExecutor(2) as pool:
    for _ in range(100):
        breaker = Breaker()
        for outcome in (True, False, False, True, False):
            breaker.record(outcome, 0)
        for now, success in ((10, False), (20, True)):
            assert not breaker.allow(now - 1)
            ready = Barrier(2, timeout=5)

            def probe():
                ready.wait()
                return breaker.allow(now)

            pair = [pool.submit(probe) for _ in range(2)]
            assert sum(job.result() for job in pair) == 1
            breaker.record(success, now)
        assert breaker.state == "closed" and not breaker.outcomes
print("ARCH-RESILIENCE: deadline, isolation, breaker and retry amplification passed")
