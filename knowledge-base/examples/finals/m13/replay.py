"""Two staged writers and a reader that keeps the old file open across publication."""

from pathlib import Path
import os
import subprocess
import sys
import tempfile

if os.name == "nt":
    from windows_handoff import open_reader, publish
else:
    publish = os.replace

    def open_reader(path):
        return path.open("rb")


# A worker always writes a header, even when its input will turn out to be bad.
WORKER = r"""
import sys

label = sys.argv[1]
with open(label + ".tmp", "x", encoding="ascii", newline="\n") as out:
    print(label, file=out, flush=True)
    print("ready", flush=True)
    if sys.stdin.readline() != "go\n":
        raise SystemExit(3)
    total = 0
    with open(label + ".txt", "rb") as source:
        for line in source:
            number = line[:-2] if line.endswith(b"\r\n") else line.removesuffix(b"\n")
            if not number.isdigit() or len(number) > 3:
                raise SystemExit(2)
            total += int(number)
    print(total, file=out)
"""


def start(directory, label):
    return subprocess.Popen(
        [sys.executable, "-c", WORKER, label],
        cwd=directory, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
    )


def ready(child, label):
    if child.stdout.readline() != "ready\n":
        raise RuntimeError(f"{label} did not signal readiness")
    print(f"{label} pid={child.pid} staged header")


def finish(child, label, target):
    child.stdin.write("go\n")
    child.stdin.close()
    status = child.wait(timeout=5)
    stage = target.parent / (label + ".tmp")
    print(f"{label} wait={status}, before={target.read_text().splitlines()}")
    if status == 0:
        publish(stage, target)
    else:
        stage.unlink()
    print(f"{label} after={target.read_text().splitlines()}, stage={stage.exists()}")
    return status


def replay(last_line, expected_status, *, newline="\n"):
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        target = root / "current"
        target.write_bytes(b"old\n0\n")
        (root / "A.txt").write_bytes(f"12{newline}{last_line}{newline}".encode("utf-8"))
        (root / "B.txt").write_bytes(f"9{newline}4{newline}".encode("ascii"))
        with start(root, "A") as a:
            ready(a, "A")
            with start(root, "B") as b:
                ready(b, "B")
                b_status = finish(b, "B", target)
                assert b_status == 0 and target.read_bytes() == b"B\n13\n"
            with open_reader(target) as saved:
                original = os.fstat(saved.fileno())
                assert os.path.samestat(original, target.stat())
                a_status = finish(a, "A", target)
                assert os.path.samestat(original, target.stat()) == (a_status != 0)
                assert saved.tell() == 0
                previous = saved.read()
                print("saved handle", previous.decode("ascii").splitlines())
        assert previous == b"B\n13\n" and saved.closed
        assert a_status == expected_status
        assert target.read_bytes() == (b"A\n20\n" if expected_status == 0 else b"B\n13\n")
        assert not list(root.glob("*.tmp"))
        assert all(p.stdin.closed and p.stdout.closed for p in [a, b])
    assert not root.exists()


def trace(frames):
    slots = [None, None]
    fifo = []
    hits = faults = 0
    for address in [0, 1, 2, 4, 0, 8, 9, 2, 4, 0]:
        block = address // 2
        slot = block % 2
        hit = slots[slot] == block
        hits += hit
        slots[slot] = block

        page = address // 4
        fault = page not in fifo
        if fault:
            faults += 1
            if len(fifo) == frames:
                fifo.pop(0)
            fifo.append(page)
        print(address, slots, "hit" if hit else "miss", fifo, "fault" if fault else "resident")
    print(f"frames={frames}, hits={hits}, faults={faults}")
    return hits, faults


if __name__ == "__main__":
    replay("8", 0)
    replay("x", 2)
    replay("月", 2)
    replay("8", 0, newline="\r\n")
    assert trace(2) == (3, 5)
    assert trace(3) == (3, 3)
