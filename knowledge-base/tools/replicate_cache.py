"""R1–R3. Run the P5 answer, independently reconstruct reads, and cross-check the record."""
import argparse
import csv
from hashlib import sha256
from math import ceil
import platform
import runpy
import sys
from tempfile import TemporaryDirectory
from pathlib import Path

from check_p2 import publish, serialize
from project_checks import KB, block, need

RECORD = KB / "examples" / "cache_results.tsv"


def trace(start):
    events = []
    for tick in range(20):
        if tick == 1:
            events.append((tick,"A","W"))
        events.append((tick,"A","F" if start <= tick < start+2 else "R"))
    return events


def reconstruct(events, ttl):
    """Recompute from the whole prefix using an expiry instant and version count."""
    last_fill = {}
    reads = []
    for i, (now, room, kind) in enumerate(events):
        if kind == "W":
            continue
        updates = [t for t,key,op in events[:i] if key == room and op == "W"]
        expiry, label = last_fill.get(room, (-1,None))
        if expiry > now:
            cost = 2
        elif kind == "R":
            label, cost = len(updates), 30
            last_fill[room] = now+ttl, label
        else:
            label, cost = None, 1000
        overdue = sum(t+5 <= now for t in updates)
        reads.append((label,cost,label is not None and label < overdue))
    return reads


def replicate(replay):
    table = ["failure_start\tttl\treads\thits\ttimeouts\tlate\tp95_ms\tmean_ms"]
    raw = []
    for start in (5,8):
        events = trace(start)
        for ttl in (0,4,8):
            rows = replay(events.copy(), ttl)
            need(rows == reconstruct(events,ttl), f"逐项复算不一致 {start}/{ttl}")
            times = sorted(cost for _,cost,_ in rows)
            n = len(rows)
            late = sum(flag for _,_,flag in rows)
            values = (start,ttl,n,times.count(2),times.count(1000),late,
                      times[ceil(n*0.95)-1],sum(times)/n)
            table.append("\t".join(map(str,values)))
            raw.append(dict(start=start, ttl=ttl, events=events, reads=rows))
    return ("\n".join(table)+"\n").encode(), raw


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="新的复算目录")
    args = parser.parse_args()
    source = block("P5")
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/"answer.py"
        path.write_text(source, encoding="utf-8")
        replay = runpy.run_path(str(path))["replay"]
        table, raw = replicate(replay)
        # A plausible but incorrect implementation looks only at the latest write.
        demo = [(0,"A","R"),(1,"A","W"),(5,"A","W"),(6,"A","R")]
        need(reconstruct(demo,8)[-1] == (0,2,True), "漏掉首个更新")
        need(replay(demo,8) == reconstruct(demo,8), "多个更新")
    print(table.decode(), end="")
    need(RECORD.read_bytes().replace(b"\r\n",b"\n") == table, "与提交的结果表不一致")
    print("PASS 120 次读取，逐项与独立算法一致", sha256(table).hexdigest())
    if args.out:
        report = dict(python=sys.version, platform=platform.platform(),
                      answer_sha256=sha256(source.encode()).hexdigest(),
                      runner_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                      events_sha256=sha256(serialize(raw)).hexdigest(),
                      table_sha256=sha256(table).hexdigest())
        publish(args.out/"raw.json",raw)
        publish(args.out/"environment.json",report)
        publish(args.out/"summary.json", list(csv.DictReader(table.decode().splitlines(), delimiter="\t")))


if __name__ == "__main__":
    main()
