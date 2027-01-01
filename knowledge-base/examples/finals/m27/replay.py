"""See the merge parents, revert with each mainline, and repair a display job."""

import sys

sys.dont_write_bytecode = True
from fixture import prepared  # noqa: E402


def exercise(lab):
    git, a, b = lab.git, lab.a, lab.b
    assert git(a, "status", "--porcelain") == ""
    git(a, "merge", "--no-edit", "origin/events", expected=1)
    assert "UU title.txt" in git(a, "status", "--short")
    stages = [git(a, "show", f":{i}:title.txt") for i in (1, 2, 3)]
    assert stages == ["title=Week", "title=North", "title=Evening"]
    git(a, "merge", "--abort")
    assert git(a, "rev-parse", "HEAD") == lab.A
    assert git(a, "status", "--porcelain") == ""
    assert (a / "title.txt").read_text() == "title=North\n" and not (a / "hours.txt").exists()

    git(a, "merge", "--no-edit", "origin/events", expected=1)
    (a / "title.txt").write_text("title=North Evening\n")
    git(a, "add", "--", "title.txt")
    git(a, "commit", "-m", "Merge event hours")
    merge, first, second = git(a, "rev-list", "--parents", "-n", "1", "HEAD").split()
    assert (first, second) == (lab.A, lab.B)
    git(a, "push", "origin", "main")
    (a / "memo.txt").write_text("Keep this note\n")
    git(a, "add", "--", "memo.txt")
    git(a, "commit", "-m", "Independent note")
    note = git(a, "rev-parse", "HEAD")
    git(a, "push", "origin", "main")
    assert git(a, "show", "HEAD:title.txt") == "title=North Evening"

    # An unshared branch in the second clone compares the opposite mainline.
    git(b, "fetch", "origin")
    git(b, "switch", "-c", "comparison", note)
    git(b, "revert", "--no-edit", "-m", "2", merge)
    assert git(b, "show", "HEAD:title.txt") == "title=Evening"
    assert git(b, "ls-tree", "--name-only", "HEAD").splitlines() == [
        "hours.txt", "memo.txt", "title.txt",
    ]

    git(a, "revert", "--no-edit", "-m", "1", merge)
    revert = git(a, "rev-parse", "HEAD")
    assert git(a, "rev-parse", "HEAD^") == note
    git(a, "push", "origin", "main")
    git(b, "fetch", "origin")
    git(b, "switch", "main")
    git(b, "merge", "--ff-only", "origin/main")
    assert git(b, "rev-parse", "HEAD") == git(lab.shared, "rev-parse", "main") == revert
    assert git(b, "ls-tree", "--name-only", "HEAD").splitlines() == [
        "map.txt", "memo.txt", "title.txt",
    ]
    assert git(b, "show", "HEAD:title.txt") == "title=North"
    assert git(b, "show", "HEAD:memo.txt") == "Keep this note"
    git(b, "merge-base", "--is-ancestor", lab.B, "HEAD")
    git(b, "merge", "--ff-only", "origin/events")
    assert git(b, "rev-parse", "HEAD") == revert
    assert set(git(b, "rev-list", "HEAD").splitlines()) == {
        lab.G, lab.A, lab.B, merge, note, revert,
    }
    git(b, "log", "--graph", "--oneline", "main")

    code, log = lab.service("title.txt")
    assert code == 2 and "MISSING_TITLE" in log
    assert lab.report.read_text() == "Yesterday\n"
    assert not (lab.runtime / "title.txt").exists()
    assert (a / "title.txt").read_text() == "title=North\n"
    code, log = lab.service(a / "title.txt")
    assert code == 0 and "MISSING_TITLE" not in log
    assert lab.report.read_text() == "North\n"
    for clone in (a, b):
        assert git(clone, "status", "--porcelain") == ""


if __name__ == "__main__":
    with prepared() as lesson:
        exercise(lesson)
    print("merge, both mainlines, shared history and service checks OK")
