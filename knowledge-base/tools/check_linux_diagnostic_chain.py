"""Synthetic diagnostic evidence only; no host processes/services touched."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Evidence:
    minute: int
    pid: int
    error: str


def relevant_error(events, *, from_minute, pid):
    return [e for e in events if e.minute >= from_minute and e.pid == pid]


logs = [
    Evidence(540, 101, "permission denied"),  # old process at 09:00
    Evidence(605, 4242, "no space left on device"),
    Evidence(606, 4242, "upload failed"),
]
current = relevant_error(logs, from_minute=604, pid=4242)
assert [e.error for e in current] == ["no space left on device", "upload failed"]
assert not relevant_error(logs, from_minute=604, pid=101)
snapshot = {"target_mount": "/srv/data", "bytes_free": 10_000_000, "inodes_free": 0}
assert snapshot["bytes_free"] > 0 and snapshot["inodes_free"] == 0
assert snapshot["target_mount"] == "/srv/data"
print("TOOL-LINUX: time/PID correlation and bytes-vs-inode evidence model passed")
