"""Compile/run the self-authored teaching EVP example with installed OpenSSL 3."""

import pathlib
import subprocess
import tempfile


src = pathlib.Path(__file__).with_suffix(".c")
prefix = next(
    (p for p in (
        pathlib.Path("/opt/homebrew/opt/openssl"),
        pathlib.Path("/opt/homebrew/opt/openssl@3"),
        pathlib.Path("/opt/homebrew/opt/openssl@4"),
    ) if (p / "include" / "openssl" / "evp.h").is_file()),
    pathlib.Path("/opt/homebrew/opt/openssl"),
)
with tempfile.TemporaryDirectory(prefix="crypto-aead-") as td:
    exe = pathlib.Path(td) / "check"
    subprocess.run(["clang", "-Wall", "-Wextra", "-Werror", "-I" + str(prefix / "include"),
                    str(src), "-L" + str(prefix / "lib"), "-lcrypto", "-o", str(exe)],
                   check=True, capture_output=True, text=True)
    run = subprocess.run([str(exe)], check=True, capture_output=True, text=True)
    assert "replay boundary passed" in run.stdout
    print(run.stdout.strip())
