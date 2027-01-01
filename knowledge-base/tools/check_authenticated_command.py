"""Independent checks for the bounded HMAC command teaching workflow."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import hashlib
import hmac
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
from authenticated_command import Receiver, demonstration, issue, message_bytes  # noqa: E402

old = b"public-demo-secret-000000000000"
new = b"public-demo-secret-111111111111"
bob = b"public-demo-secret-222222222222"

# Independently construct the on-wire authenticated bytes for one packet.
def field(value: bytes) -> bytes:
    return len(value).to_bytes(4, "big") + value


expected = b"quota-command-v1\0" + b"".join(
    field(value)
    for value in (b"alice-v1", (1).to_bytes(8, "big"), b"alice", (7).to_bytes(2, "big"))
)
assert message_bytes("alice-v1", 1, "alice", 7) == expected
first = issue("alice-v1", old, 1, "alice", 7)
assert first.tag == hmac.new(old, expected, hashlib.sha256).digest()

receiver = Receiver({"alice-v1": ("alice", old), "bob-v1": ("bob", bob)})
assert receiver.process(first) == "APPLIED"
assert receiver.limits == {"alice": 7}
for changed in (replace(first, limit=8), replace(first, target="bob"), replace(first, tag=b"0" * 32)):
    assert receiver.process(changed) == "AUTH"
assert receiver.process(first) == "REPLAY"
assert receiver.process(issue("alice-v1", old, 2, "bob", 8)) == "DENIED"
assert receiver.limits == {"alice": 7}
assert receiver.process(issue("bob-v1", bob, 1, "bob", 3)) == "APPLIED"
assert receiver.highest_sequence == {"alice": 1, "bob": 1}

receiver.rotate("alice-v1", "alice-v2", new)
assert receiver.process(issue("alice-v1", old, 2, "alice", 8)) == "KEY"
assert receiver.process(issue("alice-v2", new, 1, "alice", 8)) == "REPLAY"
assert receiver.process(issue("alice-v2", new, 2, "alice", 8)) == "APPLIED"
assert receiver.limits == {"alice": 8, "bob": 3}
assert receiver.process(replace(first, sequence=0)) == "FORMAT"

# Single-process concurrent duplicate requests still have one state transition.
concurrent = Receiver({"alice-v1": ("alice", old)})
packet = issue("alice-v1", old, 9, "alice", 10)
with ThreadPoolExecutor(max_workers=12) as pool:
    outcomes = list(pool.map(concurrent.process, [packet] * 24))
assert outcomes.count("APPLIED") == 1, outcomes
assert outcomes.count("REPLAY") == 23, outcomes
assert concurrent.highest_sequence == {"alice": 9}
assert concurrent.limits == {"alice": 10}

assert demonstration() == ["APPLIED", "REPLAY", "AUTH", "KEY", "APPLIED"]
print("PASS: independent frame/tag, tamper, identity, replay, rotation, 24 concurrent duplicates")
