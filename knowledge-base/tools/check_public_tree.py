"""Preflight the tracked release tree without printing matching file contents."""
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
FORBIDDEN = {
    ".doc", ".docx", ".xls", ".xlsx", ".mov", ".mp3", ".azw", ".djvu", ".rar", ".zip",
    ".epub", ".mobi", ".azw3", ".pdf", ".ppt", ".pptx", ".mp4", ".mkv", ".apk",
    ".sqlite", ".sqlite3", ".pem", ".key", ".p12", ".pfx", ".log", ".jsonl",
}
PRIVATE = {".study", ".reader-cache", ".venv", "node_modules", "__pycache__"}
SENSITIVE = {
    "private key": rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
    "credential": rb"\b(?:gh[pousr]_[a-zA-Z0-9]{30,}|github_pat_[A-Za-z0-9_]{55,}|sk-[A-Za-z0-9_-]{36,})\b",
    "local home": rb"(?i)(?:[a-z]:[\\/](?:users|documents and settings)[\\/]|/(?:Users|home)/)[^/\s\\]+[\\/]",
    "student email": rb"(?i)\bz[0-9]{7}@[\w.]*unsw\.edu\.au\b",
}


def issues(path, data):
    if (path.suffix.lower() in FORBIDDEN or PRIVATE.intersection(path.parts)
            or path.name == ".env" or path.name.startswith(".env.") and path.name != ".env.example"):
        yield "private or unreviewed artifact"
    for label, pattern in SENSITIVE.items():
        if re.search(pattern, data):
            yield label
    if path.parent == Path(".github/workflows"):
        for line in data.splitlines():
            ref = re.match(rb"\s*(?:-\s*)?uses:\s*([^\s#]+)", line)
            if ref and not ref[1].startswith(b"./") and not re.search(rb"@[0-9a-f]{40}$", ref[1]):
                yield "action without full commit SHA"


def main():
    paths = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")[:-1]
    errors = 0
    included = set((ROOT / ".dockerignore").read_text(encoding="utf-8").splitlines())
    for name in ("LICENSE", "SECURITY.md", "THIRD_PARTY_NOTICES.md"):
        if name not in paths or "!/" + name not in included:
            print(f"{name}: include release documents in the reader image", file=sys.stderr)
            errors += 1
    for name in paths:
        path = ROOT / name
        if path.is_symlink() or not path.is_file():
            print(f"{name}: review missing file or symlink", file=sys.stderr)
            errors += 1
            continue
        for problem in issues(Path(name), path.read_bytes()):
            print(f"{name}: {problem}", file=sys.stderr)
            errors += 1
    if errors:
        raise SystemExit(f"{errors} items require review")
    print(f"PASS {len(paths)} tracked files, common private artifacts and action pins")


if __name__ == "__main__":
    main()
