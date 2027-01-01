"""Compare bounded deque queue behavior with a simple list-based oracle."""

import argparse
import importlib.util
import itertools
import json
import subprocess
import sys
from datetime import date
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROGRAM = ROOT / "examples/ticket_queue.py"
spec = importlib.util.spec_from_file_location("ticket_queue", PROGRAM)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def oracle(initial, arrivals, capacity):
    waiting = list(initial)
    served, rejected = [], []
    if waiting:
        served.append(waiting.pop(0))
    for ticket in arrivals:
        if len(waiting) == capacity:
            rejected.append(ticket)
        else:
            waiting.append(ticket)
    while waiting:
        served.append(waiting.pop(0))
    return served, rejected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, help="Also save JSON to a new local file.")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run without -O so all checks execute.")
    cases = 0
    for capacity in range(1, 4):
        for initial_len in range(capacity + 1):
            for arrivals_len in range(4):
                for items in itertools.product("AB", repeat=initial_len + arrivals_len):
                    initial = list(items[:initial_len])
                    arrivals = list(items[initial_len:])
                    snapshot = (initial[:], arrivals[:])
                    actual = module.process_tickets(initial, arrivals, capacity)
                    assert actual == oracle(initial, arrivals, capacity)
                    assert (initial, arrivals) == snapshot
                    assert len(actual[0]) + len(actual[1]) == initial_len + arrivals_len
                    cases += 1
    assert module.process_tickets(["A", "B"], ["C", "D"], 2) == (["A", "B", "C"], ["D"])
    for initial, capacity in [([], 0), (["A", "B"], 1)]:
        try:
            module.process_tickets(initial, [], capacity)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid initial state accepted")
    cli = subprocess.run([sys.executable, str(PROGRAM)], capture_output=True, text=True, check=True)
    assert cli.stdout.strip() == "(['A', 'B', 'C'], ['D'])"
    report = {"date": date.today().isoformat(), "program": "examples/ticket_queue.py", "python": sys.version.split()[0], "exhaustive_small_cases": cases, "extra_boundary_cases": 3, "result": "passed", "limits": "Sequential model only; the list oracle checks behavior, not deque speed or concurrency."}
    if args.report is not None:
        try:
            with args.report.open("x", encoding="utf-8") as output:
                json.dump(report, output, ensure_ascii=False, indent=2)
                output.write("\n")
        except OSError as error:
            parser.error(str(error))
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
