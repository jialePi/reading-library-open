"""Independent-process replay, rotation, crash-boundary and concurrent checks."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "examples"))
from authenticated_command import issue  # noqa: E402
from persistent_authenticated_command import PersistentReceiver  # noqa: E402

SCRIPT = ROOT / "examples" / "persistent_authenticated_command.py"
ALICE_OLD = b"public-demo-secret-000000000000"
ALICE_NEW = b"public-demo-secret-111111111111"
BOB = b"public-demo-secret-222222222222"


def submit(db_path, packet, crash=None):
    command = [sys.executable, str(SCRIPT), "--db", str(db_path),
               "--key-id", packet.key_id, "--sequence", str(packet.sequence),
               "--target", packet.target, "--limit", str(packet.limit),
               "--tag-hex", packet.tag.hex()]
    if crash:
        command += ["--crash", crash]
    return subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=10)


def state(db_path):
    return PersistentReceiver(db_path).state()


def check():
    with tempfile.TemporaryDirectory() as folder:
        db_path = Path(folder) / "quota.sqlite3"
        receiver = PersistentReceiver(db_path)
        receiver.provision("alice-v1", "alice", ALICE_OLD)
        receiver.provision("bob-v1", "bob", BOB)
        first = issue("alice-v1", ALICE_OLD, 1, "alice", 7)
        assert submit(db_path, first).stdout.strip() == "APPLIED"
        assert submit(db_path, first).stdout.strip() == "REPLAY"
        assert submit(db_path, replace(first, limit=8)).stdout.strip() == "AUTH"
        assert submit(db_path, issue("alice-v1", ALICE_OLD, 2, "bob", 8)).stdout.strip() == "DENIED"
        assert state(db_path)["principals"]["alice"] == {"highest_sequence": 1, "limit": 7}
        assert submit(db_path, issue("bob-v1", BOB, 1, "bob", 3)).stdout.strip() == "APPLIED"

        second = issue("alice-v1", ALICE_OLD, 2, "alice", 8)
        before = submit(db_path, second, "before_commit")
        assert before.returncode == 73 and before.stdout == ""
        assert state(db_path)["principals"]["alice"] == {"highest_sequence": 1, "limit": 7}
        assert submit(db_path, second).stdout.strip() == "APPLIED"
        third = issue("alice-v1", ALICE_OLD, 3, "alice", 9)
        after = submit(db_path, third, "after_commit")
        assert after.returncode == 74 and after.stdout == ""
        assert state(db_path)["principals"]["alice"] == {"highest_sequence": 3, "limit": 9}
        assert submit(db_path, third).stdout.strip() == "REPLAY"

        receiver.rotate("alice-v1", "alice-v2", ALICE_NEW)
        assert submit(db_path, issue("alice-v1", ALICE_OLD, 4, "alice", 10)).stdout.strip() == "KEY"
        assert submit(db_path, issue("alice-v2", ALICE_NEW, 3, "alice", 10)).stdout.strip() == "REPLAY"
        assert submit(db_path, issue("alice-v2", ALICE_NEW, 4, "alice", 10)).stdout.strip() == "APPLIED"
        assert state(db_path)["keys"]["alice-v1"]["active"] is False
        assert state(db_path)["keys"]["alice-v2"]["active"] is True

        duplicate = issue("alice-v2", ALICE_NEW, 5, "alice", 11)
        with ThreadPoolExecutor(max_workers=12) as pool:
            processes = list(pool.map(lambda _: submit(db_path, duplicate), range(24)))
        assert all(p.returncode == 0 for p in processes), [p.stderr for p in processes if p.returncode]
        outcomes = [p.stdout.strip() for p in processes]
        assert outcomes.count("APPLIED") == 1 and outcomes.count("REPLAY") == 23
        final = state(db_path)
        assert final["principals"]["alice"] == {"highest_sequence": 5, "limit": 11}
        assert final["principals"]["bob"] == {"highest_sequence": 1, "limit": 3}

        # Use a separate teaching database so the original walkthrough stays intact.
        bounds = Path(folder) / "bounds.sqlite3"
        PersistentReceiver(bounds).provision("bob-v1", "bob", BOB)
        for n in (2**63 - 1, 2**63, 2**64 - 1):
            packet = issue("bob-v1", BOB, n, "bob", 4)
            assert submit(bounds, packet).stdout.strip() == "APPLIED"
            assert submit(bounds, packet).stdout.strip() == "REPLAY"
            older = issue("bob-v1", BOB, n - 1, "bob", 3)
            assert submit(bounds, older).stdout.strip() == "REPLAY"
            assert state(bounds)["principals"]["bob"] == {"highest_sequence": n, "limit": 4}
    print(json.dumps({"before_commit_exit": 73, "after_commit_exit": 74,
                      "concurrent_independent_processes": 24,
                      "duplicate_outcomes": {"APPLIED": 1, "REPLAY": 23},
                      "final_alice_sequence": 5, "final_alice_limit": 11,
                      "old_key_after_rotation": "KEY",
                      "new_key_old_sequence": "REPLAY"}, sort_keys=True))


if __name__ == "__main__":
    check()
