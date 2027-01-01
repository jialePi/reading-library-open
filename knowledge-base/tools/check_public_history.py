"""Report aggregate release risks without displaying paths, addresses or matches."""
from collections import Counter, defaultdict
from pathlib import Path
import re
import subprocess

from check_public_tree import ROOT, issues


def git(root, *args):
    return subprocess.check_output(["git", "--no-replace-objects", *args], cwd=root)


def file_versions(root, refs):
    # A single blob can reappear as a different filename. Check every path, even
    # for deleted files, merge-only additions and pure renames.
    raw = git(root, "log", "--no-abbrev", "--no-renames", "--raw", "-m", "--root",
              "--format=", "--diff-filter=AMT", "-z", *refs)
    entries = raw.split(b"\0")
    versions = defaultdict(set)
    special = set()
    for header, name in zip(entries[:-1:2], entries[1::2], strict=True):
        _, mode, _, obj, _ = header.split()
        if mode not in (b"100644", b"100755"):
            special.add(name)
        if mode != b"160000":
            versions[obj].add(Path(name.decode("utf-8", errors="replace")))
    return versions, len(special)


def personal(address):
    addr = address.lower()
    return not (addr.endswith(b"@users.noreply.github.com") or
                addr in (b"noreply@github.com", b"web-flow@github.com"))


def scan(root, refs):
    findings = Counter()
    versions, special = file_versions(root, refs)
    if special:
        findings["symlinks or submodules"] = special
    with subprocess.Popen(["git", "--no-replace-objects", "cat-file", "--batch"],
                          cwd=root, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
        for obj, names in versions.items():
            proc.stdin.write(obj + b"\n")
            proc.stdin.flush()
            sha, kind, raw_size = proc.stdout.readline().split()
            if sha != obj or kind != b"blob":
                raise ValueError("Incomplete Git history")
            size = int(raw_size)
            if size > 8 * 1024 * 1024:
                findings["large files requiring manual review"] += 1
                # Drain the batch stream without holding unbounded data in RAM.
                while size:
                    chunk = proc.stdout.read(min(size, 65536))
                    if not chunk:
                        raise ValueError("Incomplete Git object")
                    size -= len(chunk)
                data = b""
            else:
                data = proc.stdout.read(size)
            if proc.stdout.read(1) != b"\n":
                raise ValueError("Incomplete Git object")
            findings.update({problem for path in names for problem in issues(path, data)})
        proc.stdin.close()
    if proc.returncode:
        raise ValueError("Git could not read every file version")

    commits = git(root, "log", "--format=%ae%x00%ce%x00%B", "-z", *refs).split(b"\0")
    for author, committer, message in zip(commits[:-1:3], commits[1::3], commits[2::3], strict=True):
        if personal(author) or personal(committer):
            findings["commits with non-relay email"] += 1
        findings.update(issues(Path("message"), message))
    for ref in refs:
        findings.update(issues(Path("ref"), ref))
        if git(root, "cat-file", "-t", ref).strip() == b"tag":
            tag = git(root, "cat-file", "tag", ref)
            findings.update(issues(Path("tag"), tag))
            if any(personal(a) for a in re.findall(rb"^tagger .*<([^>]+)>", tag, re.M)):
                findings["tags with non-relay email"] += 1
    return len(commits) // 3, len(versions), findings


def main():
    if git(ROOT, "rev-parse", "--is-shallow-repository").strip() != b"false":
        raise SystemExit("Use a complete clone to review history")
    refs = git(ROOT, "for-each-ref", "--format=%(refname)", "refs/remotes/origin",
               "refs/tags").splitlines()
    refs = [ref for ref in refs if ref != b"refs/remotes/origin/HEAD"]
    if b"refs/remotes/origin/main" not in refs:
        raise SystemExit("Fetch origin/main and the release refs first")
    count, blobs, findings = scan(ROOT, refs)
    print(f"Scanned {len(refs)} cached remote refs and tags, {count} commits, {blobs} file versions")
    for label, amount in sorted(findings.items()):
        print(f"REVIEW {label}: {amount}")
    if findings:
        raise SystemExit(1)
    print("No pattern matches. Review rights, release attachments and remote-only refs separately.")


if __name__ == "__main__":
    main()
