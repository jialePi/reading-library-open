"""Teaching-only primitive boundary checks using stdlib and ephemeral OpenSSL key."""

import hashlib
import hmac
import pathlib
import subprocess
import tempfile


seen = {}
collision = None
for i in range(257):
    msg = f"candidate-{i}".encode()
    truncated = hashlib.sha256(msg).digest()[:1]
    if truncated in seen:
        collision = (seen[truncated], msg)
        break
    seen[truncated] = msg
assert collision and collision[0] != collision[1]
assert hashlib.sha256(collision[0]).digest()[:1] == hashlib.sha256(collision[1]).digest()[:1]

key = b"public-teaching-key-not-for-production"
message = b"version=7;mode=read"
tag = hmac.digest(key, message, "sha256")
assert hmac.compare_digest(tag, hmac.digest(key, message, "sha256"))
assert not hmac.compare_digest(tag, hmac.digest(key, b"version=7;mode=write", "sha256"))
assert hmac.compare_digest(tag, hmac.digest(key, message, "sha256"))  # replay unchanged


def frame(*parts):
    return b"".join(len(p).to_bytes(4, "big") + p for p in parts)


assert b"ab" + b"c" == b"a" + b"bc"
assert frame(b"ab", b"c") != frame(b"a", b"bc")

with tempfile.TemporaryDirectory(prefix="crypto-primitive-") as td:
    p = pathlib.Path(td)
    (p / "msg").write_bytes(message)
    (p / "tampered").write_bytes(b"version=7;mode=write")
    commands = [
        ["openssl", "genpkey", "-algorithm", "ED25519", "-out", str(p / "sk")],
        ["openssl", "pkey", "-in", str(p / "sk"), "-pubout", "-out", str(p / "pk")],
        ["openssl", "pkeyutl", "-sign", "-rawin", "-inkey", str(p / "sk"), "-in", str(p / "msg"), "-out", str(p / "sig")],
    ]
    for cmd in commands:
        subprocess.run(cmd, check=True, capture_output=True)

    def verify(path):
        return subprocess.run(["openssl", "pkeyutl", "-verify", "-rawin", "-pubin", "-inkey", str(p / "pk"), "-in", str(path), "-sigfile", str(p / "sig")], capture_output=True).returncode == 0

    assert verify(p / "msg") and not verify(p / "tampered")
print("CRYPTO-PRIMITIVE: toy collision, HMAC/replay, framing and ephemeral signature checks passed")
