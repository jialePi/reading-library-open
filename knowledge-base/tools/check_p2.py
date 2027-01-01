"""P2 exercise runner. Only execute trusted local submissions, never untrusted files."""

import argparse
from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import runpy
from tempfile import NamedTemporaryFile

KB = Path(__file__).resolve().parents[1]
DATA = KB / "examples" / "p2"
OUTPUT = KB.parent / ".study" / "p2"
# Pin the published classroom fixtures. Normalize Git's CRLF checkout on Windows.
DIGESTS = {
    "development.tsv": "505dbd309147216c213db0fa66d1e306cd1973e0fa3dd89dc9fb4b1df2b4f626",
    "development-fix.tsv": "0077b9905dda4fae1bb7bdaa1bd30b81ecb6af16a3aa647e9b4f48a0af9ffee3",
    "holdout.tsv": "9d952e9618507599c68dcc266fbfe45acaae7705c7ac02b1afbffc9fee0e9db9",
    "holdout-fix.tsv": "c173d3ae4581d823ed7c44b78af2d15d26db96766f0444737de1bec77c587742",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fixture(name, hashes):
    data = (DATA / name).read_bytes().replace(b"\r\n", b"\n")
    hashes[name] = sha256(data).hexdigest()
    require(hashes[name] == DIGESTS[name], f"{name} 与教学版本不符，请保留改动并另取原始副本")
    return [line.split("\t") for line in data.decode().splitlines()[1:]]


def partition(rows):
    sessions, readers = set(), {}
    for sid, rid, split, _, _ in rows:
        require(sid not in sessions, f"{sid} 重复")
        sessions.add(sid)
        require(readers.setdefault(rid, split) == split, f"{rid} 跨集合")


def revised(work, rows, changes):
    source = rows.copy()
    result = work["revise"](rows, changes.copy())
    require(rows == source, "revise 改动了原始列表")
    require(type(result) is list and len(result) == len(rows), "核对更正前后的行数")
    updates = {sid: new for sid, _, new in changes}
    for before, after in zip(rows, result):
        expected = (*before[:4], updates.get(before[0], before[4]))
        require(after == expected and type(after[4]) is type(expected[4]),
                f"{before[0]} 更正时请保留顺序、未改字段与缺失值")
    return result


def load_batch(work, name, version, hashes):
    rows = [(s, r, split, int(x), None if y == "NA" else int(y))
            for s, r, split, x, y in fixture(name + ".tsv", hashes)]
    if version == "v1":
        return rows
    changes = [(s, int(old), int(new)) for s, old, new in fixture(name + "-fix.tsv", hashes)]
    return revised(work, rows, changes)


def exact(values):
    return all(type(v) in (int, F) for v in values)


def selection(work, rows):
    train = [(x, y) for _, _, split, x, y in rows if split == "train" and y is not None]
    valid = [(x, y) for _, _, split, x, y in rows if split == "valid" and y is not None]
    mean, w, b, vm, vl, winner = work["choose"](rows.copy())
    require(exact([mean, w, b, vm, vl]), "choose 用 int 或 Fraction 返回精确值")
    require(len(train) * mean == sum(y for x, y in train), "均值应只用有标签的训练行")
    # Check the two normal equations instead of repeating the learner's fit.
    for power in (0, 1):
        require(sum(x ** power * (w*x + b - y) for x, y in train) == 0,
                "请检查训练残差分别与常数列、页数列的内积")
    require(len(valid) * vm == sum(abs(mean-y) for x, y in valid)
            and len(valid) * vl == sum(abs(w*x+b-y) for x, y in valid),
            "按有标签的验证会话等权算 MAE，勿提前舍入")
    require(winner == ("mean" if vm <= vl else "line"), "验证误差较低者胜，同分取 mean")
    return dict(mean=str(mean), w=str(w), b=str(b), valid_mean=str(vm),
                valid_line=str(vl), winner=winner)


def scores(work, errors):
    micro, macro = work["summarize"](errors.copy())
    require(exact([micro, macro]), "summarize 请用精确值")
    counts = Counter(rid for rid, _ in errors)
    require(micro * len(errors) == sum(e for _, e in errors), "会话平均分母有误")
    require(macro * len(counts) == sum(F(e, counts[r]) for r, e in errors),
            "每位读者先在组内平均，再给每人相同的权重")
    return dict(session_mae=str(micro), reader_mae=str(macro))


def must_reject(function, *args):
    try:
        function(*args)
    except ValueError:
        return
    raise ValueError(f"{function.__name__} 对此输入须抛 ValueError，收到 {args!r}")


def practice(work):
    rows = [("S21", "R01", "train", 1, 0), ("S22", "R01", "train", 3, 4),
            ("S23", "R02", "valid", 1, 1), ("S24", "R03", "train", 5, None)]
    selection(work, rows)  # Tie on validation.
    selection(work, revised(work, rows, [("S21", 0, 2), ("S23", 1, 2)]))
    for bad in [[("S98", 0, 3)], [("S21", 0, 1), ("S22", 9, 2)],
                [("S21", 0, 2)] * 2, [("S24", 0, 4)]]:
        copy = rows.copy()
        must_reject(work["revise"], copy, bad)
        require(copy == rows, "更正失败时也要保留原输入")
    must_reject(work["choose"], rows[1:])
    must_reject(work["choose"], rows[:2])
    must_reject(work["choose"], rows[2:])
    scores(work, [("R01", F(1, 2)), ("R02", F(4)), ("R01", F(0))])
    must_reject(work["summarize"], [])


def serialize(obj):
    return (json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode()


def publish(path, obj):
    """A completed file becomes visible once. Never replace a previous result."""
    payload = serialize(obj)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = NamedTemporaryFile(dir=path.parent, delete=False)
    scratch = Path(tmp.name)
    try:
        with tmp:
            tmp.write(payload)
        try:
            path.hardlink_to(scratch)
        except FileExistsError:
            require(path.read_bytes() == payload, f"{path} 已有不同内容，请用新的 --out 目录")
    finally:
        scratch.unlink(missing_ok=True)


def report(work, test, plan, hashes):
    model = plan["model"]
    mean, w, b = (F(model[k]) for k in ("mean", "w", "b"))
    detail, excluded = [], []
    errors = {"mean": [], "line": []}
    for sid, rid, split, x, y in test:
        require(split == "test", f"{sid} 应属于测试集")
        if y is None:
            excluded.append(sid)
            continue
        predictions = {"mean": mean, "line": w*x+b}
        for key, pred in predictions.items():
            errors[key].append((rid, abs(pred-y)))
        detail.append(dict(id=sid, reader=rid, pages=x, minutes=y,
                           mean=str(mean), line=str(predictions["line"])))
    metrics = {key: scores(work, values) for key, values in errors.items()}
    return dict(version=plan["version"], plan_sha256=sha256(serialize(plan)).hexdigest(),
                inputs=hashes, winner=model["winner"], metrics=metrics, rows=detail,
                sessions=len(detail), readers=len({row["reader"] for row in detail}),
                missing=excluded)


def run(action, submission, version, output):
    code = submission.read_bytes()
    work = runpy.run_path(str(submission))
    for name in ("revise", "choose", "summarize"):
        require(callable(work.get(name)), f"作答中缺少函数 {name}")
    practice(work)
    if action == "practice":
        return "热身用例通过。先写下划分与决胜规则，再运行 freeze。"
    folder = output / version
    frozen = folder / "selection.json"
    hashes = {}
    development = load_batch(work, "development", version, hashes)
    partition(development)
    plan = dict(version=version, inputs=hashes.copy(), code_sha256=sha256(code).hexdigest(),
                model=selection(work, development),
                excluded=[s for s, _, _, _, y in development if y is None])
    if action == "freeze":
        publish(frozen, plan)
        return f"{frozen}  已冻结 {plan['model']['winner']}。先预测测试表现。"
    require(frozen.is_file(), "先运行同版本 freeze")
    require(frozen.read_bytes() == serialize(plan), "冻结记录、作答或选择已变，请在新目录重新冻结")
    # No test data is read until the development-only plan has been reproduced.
    test = load_batch(work, "holdout", version, hashes)
    partition(development + test)
    result = report(work, test, plan, hashes)
    target = folder / "report.json"
    publish(target, result)
    return f"{target}  按验证集选出的模型为 {result['winner']}，测试误差 {result['metrics']}"


def main():
    cli = argparse.ArgumentParser(description="P2 练习与版本复算。只运行自己信任的作答。")
    cli.add_argument("action", choices=["practice", "freeze", "evaluate"])
    cli.add_argument("submission", type=Path)
    cli.add_argument("version", nargs="?", choices=["v1", "v2"])
    cli.add_argument("--out", type=Path, default=OUTPUT)
    args = cli.parse_args()
    if (args.action == "practice") != (args.version is None):
        cli.error("practice 只需作答路径，freeze 和 evaluate 还需指定 v1 或 v2")
    try:
        print(run(args.action, args.submission, args.version, args.out))
    except (OSError, ValueError, TypeError, KeyError) as exc:
        raise SystemExit(f"请检查：{exc}") from exc


if __name__ == "__main__":
    main()
