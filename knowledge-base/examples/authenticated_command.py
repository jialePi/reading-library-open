"""Bounded HMAC command example. Public demo secrets; never use as a deployed protocol."""

from dataclasses import dataclass, replace
import hashlib
import hmac
from threading import Lock


@dataclass(frozen=True)
class Packet:
    key_id: str
    sequence: int
    target: str
    limit: int
    tag: bytes


def _field(value: bytes) -> bytes:
    if len(value) > 1024:
        raise ValueError("field too long")
    return len(value).to_bytes(4, "big") + value


def message_bytes(key_id: str, sequence: int, target: str, limit: int) -> bytes:
    if not isinstance(key_id, str) or not key_id.isascii() or not key_id:
        raise ValueError("invalid key id")
    if not isinstance(target, str) or not target.isascii() or not target:
        raise ValueError("invalid target")
    if type(sequence) is not int or not 1 <= sequence < 2**64:
        raise ValueError("invalid sequence")
    if type(limit) is not int or not 0 <= limit <= 100:
        raise ValueError("invalid limit")
    return b"quota-command-v1\0" + b"".join(
        _field(value)
        for value in (
            key_id.encode("ascii"),
            sequence.to_bytes(8, "big"),
            target.encode("ascii"),
            limit.to_bytes(2, "big"),
        )
    )


def issue(key_id: str, secret: bytes, sequence: int, target: str, limit: int) -> Packet:
    message = message_bytes(key_id, sequence, target, limit)
    return Packet(key_id, sequence, target, limit, hmac.new(secret, message, hashlib.sha256).digest())


class Receiver:
    def __init__(self, keys: dict[str, tuple[str, bytes]]) -> None:
        # key_id -> (preprovisioned principal, secret, active)
        self._keys = {key_id: (principal, secret, True) for key_id, (principal, secret) in keys.items()}
        self.highest_sequence: dict[str, int] = {}
        self.limits: dict[str, int] = {}
        self._lock = Lock()

    def process(self, packet: Packet) -> str:
        try:
            message = message_bytes(packet.key_id, packet.sequence, packet.target, packet.limit)
        except (ValueError, TypeError, AttributeError):
            return "FORMAT"
        with self._lock:
            record = self._keys.get(packet.key_id)
            if record is None or not record[2]:
                return "KEY"
            principal, secret, _ = record
            expected = hmac.new(secret, message, hashlib.sha256).digest()
            if not isinstance(packet.tag, bytes) or not hmac.compare_digest(expected, packet.tag):
                return "AUTH"
            if packet.target != principal:
                return "DENIED"
            if packet.sequence <= self.highest_sequence.get(principal, 0):
                return "REPLAY"
            self.highest_sequence[principal] = packet.sequence
            self.limits[principal] = packet.limit
            return "APPLIED"

    def rotate(self, old_key_id: str, new_key_id: str, new_secret: bytes) -> None:
        with self._lock:
            if not isinstance(new_key_id, str) or not new_key_id or new_key_id in self._keys:
                raise ValueError("invalid new key id")
            if not isinstance(new_secret, bytes) or len(new_secret) < 16:
                raise ValueError("invalid new key")
            old = self._keys.get(old_key_id)
            if old is None or not old[2]:
                raise ValueError("old key not active")
            principal, secret, _ = old
            self._keys[old_key_id] = (principal, secret, False)
            self._keys[new_key_id] = (principal, new_secret, True)


def demonstration() -> list[str]:
    old_secret = b"public-demo-secret-000000000000"
    new_secret = b"public-demo-secret-111111111111"
    receiver = Receiver({"alice-v1": ("alice", old_secret)})
    first = issue("alice-v1", old_secret, 1, "alice", 7)
    outcomes = [receiver.process(first), receiver.process(first)]
    outcomes.append(receiver.process(replace(issue("alice-v1", old_secret, 2, "alice", 8), limit=99)))
    receiver.rotate("alice-v1", "alice-v2", new_secret)
    outcomes.append(receiver.process(issue("alice-v1", old_secret, 2, "alice", 8)))
    outcomes.append(receiver.process(issue("alice-v2", new_secret, 2, "alice", 8)))
    return outcomes


if __name__ == "__main__":
    print(" ".join(demonstration()))
