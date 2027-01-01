"""Replay P2 with the reference program and isolated copies of all inputs and outputs."""

from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import re
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import check_p2 as p2


class P2Tests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        self.code, self.output = root / "solution.py", root / "results"
        answer = (p2.KB / "answers" / "P2.md").read_text(encoding="utf-8")
        self.source, = re.findall(r"^```python\n(.*?)^```", answer, re.M | re.S)
        self.code.write_text(self.source, encoding="utf-8")
        data = root / "data"
        data.mkdir()
        for name in p2.DIGESTS:
            copyfile(p2.DATA / name, data / name)
        self.enterContext(patch.object(p2, "DATA", data))

    def execute(self, action, version="v1"):
        return p2.run(action, self.code, version, self.output)

    def test_practice_and_freeze_do_not_require_holdout(self):
        for file in p2.DATA.glob("holdout*"):
            file.unlink()
        self.execute("practice", None)
        self.assertFalse(self.output.exists())
        for version in ("v1", "v2"):
            with self.assertRaisesRegex(ValueError, "freeze"):
                self.execute("evaluate", version)
            self.execute("freeze", version)

    def test_both_versions_and_crossed_corrections(self):
        reports = []
        for version, model, metrics in [
            ("v1", ("8", "2", "2", "3", "0", "line"), ("2", "10/9", "8/5", "8/3")),
            ("v2", ("21/2", "-1", "27/2", "13/4", "9/2", "mean"),
             ("43/10", "79/18", "53/10", "89/18")),
        ]:
            folder = self.output / version
            self.execute("freeze", version)
            frozen = (folder / "selection.json").read_bytes()
            plan = json.loads(frozen)
            fields = ("mean", "w", "b", "valid_mean", "valid_line", "winner")
            self.assertEqual(tuple(plan["model"][k] for k in fields), model)
            self.assertEqual(plan["excluded"], ["S07"])
            self.assertEqual(plan["code_sha256"], sha256(self.code.read_bytes()).hexdigest())
            inputs = {k: v for k, v in p2.DIGESTS.items() if version == "v2" or "-fix" not in k}
            self.assertEqual(plan["inputs"], {k: v for k, v in inputs.items() if k.startswith("dev")})
            self.execute("evaluate", version)
            report = json.loads((folder / "report.json").read_bytes())
            self.assertEqual(report["plan_sha256"], sha256(frozen).hexdigest())
            self.assertEqual(report["inputs"], inputs)
            self.assertEqual(report["winner"], model[-1])
            self.assertEqual((report["sessions"], report["readers"], report["missing"]), (5, 3, ["S17"]))
            self.assertEqual(tuple(report["metrics"][candidate][metric]
                                   for candidate in ("mean", "line")
                                   for metric in ("session_mae", "reader_mae")), metrics)
            reports.append({r["id"]: (F(r[report["winner"]]), r["minutes"]) for r in report["rows"]})

        def crossed(predictions, labels):
            return sum(abs(value - labels[sid][1]) for sid, (value, _) in predictions.items()) / 5

        table = [[crossed(p, y) for y in reports] for p in reports]
        self.assertEqual(table, [[F(8, 5), F(4, 5)], [F(7, 2), F(43, 10)]])

    def test_replay_keeps_existing_files(self):
        for action, name in (("freeze", "selection.json"), ("evaluate", "report.json")):
            self.execute(action)
            path = self.output / "v1" / name
            before = path.read_bytes()
            self.execute(action)
            self.assertEqual(path.read_bytes(), before)
            path.write_bytes(b"existing")
            with self.assertRaises(ValueError):
                self.execute(action)
            self.assertEqual(path.read_bytes(), b"existing")
            path.write_bytes(before)

    def test_drift_blocks_evaluation(self):
        self.execute("freeze")
        folder = self.output / "v1"
        frozen = folder / "selection.json"
        plan = json.loads(frozen.read_bytes())
        plan["model"]["winner"] = "mean"
        for path, payload in [
            (frozen, p2.serialize(plan)), (self.code, b"# changed\n" + self.code.read_bytes()),
            (p2.DATA / "development.tsv", b"bad"), (p2.DATA / "holdout.tsv", b"bad"),
        ]:
            with self.subTest(file=path.name):
                original = path.read_bytes()
                path.write_bytes(payload)
                with self.assertRaises(ValueError):
                    self.execute("evaluate")
                self.assertFalse((folder / "report.json").exists())
                path.write_bytes(original)

    def test_practice_rejects_common_errors(self):
        for old, new in [("vm <= vl", "vm < vl"), ("y is not None", "y"),
                         ("sid in patch or ", ""), ("average(part)", "sum(part)")]:
            with self.subTest(mistake=old):
                self.assertIn(old, self.source)
                self.code.write_text(self.source.replace(old, new), encoding="utf-8")
                with self.assertRaises(ValueError):
                    self.execute("practice", None)


if __name__ == "__main__":
    unittest.main()
