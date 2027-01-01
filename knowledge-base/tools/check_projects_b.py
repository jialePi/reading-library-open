"""Check M11–M20 against hand-derived boundary examples, then break one rule per project."""
import argparse
from dataclasses import dataclass
import re

from check_case_programs import SOLUTIONS, test_program


@dataclass(frozen=True)
class Probe:
    before_demo: str
    old: str
    wrong: str
    check: str


# These tests use fresh, small inputs and literal expectations. Strip the demo
# calls so they cannot intercept a mutant before it reaches the new test.
PROBES = {
    "M11": Probe(
        "rows = [(0,0,2)",
        "memory[:i+1]", "memory[:i+2]",
        """assert batch([(100,100,-100),(100,100,100)]) == [-100,0], "M11_BOUNDARY" """,
    ),
    "M12": Probe(
        "p = Q(3,10)",
        "if no <= yes", "if no < yes",
        """assert plan(1, Q(1,3), 2) == (Q(4,3), "不浇"), "M12_BOUNDARY" """,
    ),
    "M13": Probe(
        "assert simulate(1, 0)",
        'cpu["end"] = t + work', 'cpu["end"] = t + work + 1',
        """done, lost = simulate(2, 3, 2)
assert not lost and [r["end"] for r in done] == [4, 6, 8], "M13_BOUNDARY" """,
    ),
    "M14": Probe(
        'sample = b"A B',
        "groupby(names)", "groupby(sorted(names))",
        r'''assert handover(b"\xff\0X\0\xff\0",0) == (
    3, [(b"X",1),(b"\xff",2)], 1
), "M14_BOUNDARY" ''',
    ),
    "M15": Probe(
        "delivered = failed = 0",
        "1 <= value <= 8", "1 <= value < 8",
        """try:
    texts = list(receive([bytes([n]) for n in (8,65,66,67,68,69,70,71,72)]))
except ValueError as exc:
    assert str(exc) == "长度"
    texts = []
assert texts == ["ABCDEFGH"], "M15_BOUNDARY" """,
    ),
    "M16": Probe(
        'ingest([("东", 7',
        "r.seen<=?", "r.seen<?",
        """ingest([("北", 1, 2, 1, 0, 0)])
assert report(0) == [(0, "梨", 1)], "M16_BOUNDARY"
db.close()""",
    ),
    "M17": Probe(
        "fn main() {",
        "n > old", "n >= old",
        """fn main() {
    let r = report(["-", "0", "00"], &|n| n > 0).unwrap().unwrap();
    assert!(r.line == 2 && r.valid == 2 && r.peak == 0 && !r.alert, "M17_BOUNDARY");
}""",
    ),
    "M18": Probe(
        "int main() {",
        "finish[0] <= finish[1]", "finish[0] < finish[1]",
        """int main() {
    const auto t = plan({{'B',3,0},{'A',3,0}}).value();
    if (t.size() != 2 || t[0].id != 'B' || t[0].side != 0 ||
        t[1].id != 'A' || t[1].side != 0 || t[1].end != 0) {
        std::cerr << "M18_BOUNDARY";
        return 1;
    }
}""",
    ),
    "M19": Probe(
        'words, tree = parse("if visits',
        "else a < b", "else a <= b",
        """_, t = parse("if visits + 1 < 100 then 7 else 8")
assert run(t, 99) == 8, "M19_BOUNDARY" """,
    ),
    "M20": Probe(
        "events = [",
        's["free"] >= n', 's["free"] > n',
        """state = step({"free": 5, "orders": {}}, ("Z","预留",5))
assert state == {"free":0, "orders":{"Z":[5,"等待"]}}, "M20_BOUNDARY" """,
    ),
}


def check(code, probe, run):
    text = (SOLUTIONS / f"{code}.md").read_text(encoding="utf-8")
    blocks = re.findall(r"^`{3}(python|rust|cpp)\n(.*?)^`{3}$", text, re.M | re.S)
    if len(blocks) != 1:
        raise SystemExit(f"{code} 请核对参考实现的代码块")
    language, source = blocks[0]
    prefix, marker, _ = source.partition("\n" + probe.before_demo)
    if not marker or prefix.count(probe.old) != 1:
        raise SystemExit(f"{code} 参考实现已变更，请核对测试位置")
    if not run:
        return
    extra = "\n\n" + probe.check.rstrip() + "\n"
    test_program(language, prefix + extra)
    try:
        test_program(language, prefix.replace(probe.old, probe.wrong) + extra)
    except RuntimeError as error:
        # Compiler errors, missing commands and unrelated exceptions do not count.
        marker = f"{code}_BOUNDARY"
        if not re.search(rf"(?m)^(?:AssertionError: |stderr: )?{marker}$", str(error)):
            raise
    else:
        raise SystemExit(f"{code} 错误实现通过了独立测试")
    print(f"PASS {code} 原版符合预期，错误版被指定断言识别")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true", help="只在已审阅的可信版本中执行示例与错误版本")
    args = parser.parse_args()
    for code, probe in PROBES.items():
        check(code, probe, args.run)
    print("完成实测" if args.run else "仅清点，未运行", len(PROBES), "组边界与错误实现")


if __name__ == "__main__":
    main()
