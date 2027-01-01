"""Deterministic teaching simulation. No hardware timing or inference."""
import hashlib
import json
from pathlib import Path
import platform


def simulate(trace, capacity, policy):
    if type(capacity) is not int or capacity < 1 or policy not in ('FIFO', 'LRU'):
        raise ValueError('positive integer capacity and FIFO/LRU required')
    cache = []  # oldest insertion / least recent access first
    misses = 0
    for key in trace:
        if key in cache:
            if policy == 'LRU':
                cache.remove(key)
                cache.append(key)
        else:
            misses += 1
            if len(cache) == capacity:
                cache.pop(0)
            cache.append(key)
    return misses


def run():
    root = Path(__file__).resolve().parent
    raw = (root / 'inputs.json').read_bytes()
    spec = json.loads(raw)
    rows = []
    for capacity in spec['capacities']:
        for name, trace in spec['traces'].items():
            for policy in ('FIFO', 'LRU'):
                misses = simulate(trace, capacity, policy)
                rows.append(dict(trace=name, capacity=capacity, policy=policy,
                                 requests=len(trace), misses=misses,
                                 hits=len(trace)-misses))
    return dict(kind='deterministic_model_not_hardware_measurement',
                python=platform.python_version(),
                input_sha256=hashlib.sha256(raw).hexdigest(),
                code_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                rows=rows)


if __name__ == '__main__':
    print(json.dumps(run(), ensure_ascii=False, indent=2))
