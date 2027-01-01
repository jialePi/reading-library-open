"""Check time availability, pretest-only freezing and independent error counts."""

import dataclasses
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
sys.path.insert(0, str(EXAMPLES))
import classification_workflow as work
import classification_time_diagnostics as audit


rows = work.make_data(size=300)
assert len(rows) == 300 and [r.day for r in rows] == list(range(300))
work.audit_feature_times(rows, audit.FEATURES)
assert all(r.resolution_available_at > r.arrival_at for r in rows)
assert all(r.label_available_at == r.arrival_at + 24 for r in rows)
try:
    work.audit_feature_times(rows, ("resolution_hours",))
except ValueError:
    pass
else:
    raise AssertionError("post-decision feature accepted")
late_amount = [dataclasses.replace(rows[0], amount_available_at=rows[0].arrival_at + 1), *rows[1:]]
try:
    work.audit_feature_times(late_amount, audit.FEATURES)
except ValueError:
    pass
else:
    raise AssertionError("late legal feature accepted")
work.audit_label_maturity(rows[:180], 180 * 24)
try:
    work.audit_label_maturity(rows[:180], 179 * 24)
except ValueError:
    pass
else:
    raise AssertionError("unmatured training label accepted")

factory = work.make_data
seen_sizes = []
def pretest_only(*args, **kwargs):
    size = kwargs.get("size", 300)
    seen_sizes.append(size)
    assert size <= 240, "freeze generated the holdout"
    return factory(*args, **kwargs)
work.make_data = pretest_only
try:
    in_memory_plan = audit.freeze()
finally:
    work.make_data = factory
assert seen_sizes == [240]
assert in_memory_plan["chosen_steps"] == 400 and in_memory_plan["threshold"] == .2
assert in_memory_plan["rejected_future_feature"] == "resolution_hours"
assert in_memory_plan["invalid_rule_validation_accuracy"] == 1.0

with TemporaryDirectory() as directory:
    temp = Path(directory)
    plan_file, report_file = temp / "plan.json", temp / "report.json"
    frozen = subprocess.run([sys.executable, str(EXAMPLES / "classification_time_diagnostics.py"),
                             "freeze", str(plan_file)], capture_output=True, text=True,
                            timeout=10, check=True)
    assert json.loads(frozen.stdout)["plan_sha256"] == in_memory_plan["plan_sha256"]
    plan = json.loads(plan_file.read_text())
    assert plan == in_memory_plan
    evaluated = subprocess.run([sys.executable, str(EXAMPLES / "classification_time_diagnostics.py"),
                                "evaluate", str(plan_file), str(report_file)],
                               capture_output=True, text=True, timeout=10, check=True)
    assert json.loads(evaluated.stdout)["plan_sha256"] == plan["plan_sha256"]
    report = json.loads(report_file.read_text())
    assert report["test_count"] == 60
    assert abs(report["test_brier"] - .17139101111023528) < 1e-12
    assert abs(report["baseline_brier"] - .24632716049382714) < 1e-12

    # Independent 60-row count, using only frozen predictions and labels.
    test = factory(size=300)[240:]
    transform = (tuple(plan["means"]), tuple(plan["scales"]))
    scores = work.predict(test, transform, tuple(plan["weights"]))
    decisions = [int(p >= plan["threshold"]) for p in scores]
    independent = {
        "tp": sum(d == y == 1 for d, y in zip(decisions, [r.escalated for r in test])),
        "tn": sum(d == y == 0 for d, y in zip(decisions, [r.escalated for r in test])),
        "fp": sum(d == 1 and r.escalated == 0 for d, r in zip(decisions, test)),
        "fn": sum(d == 0 and r.escalated == 1 for d, r in zip(decisions, test)),
    }
    assert independent == {"tp": 25, "tn": 10, "fp": 24, "fn": 1}
    assert {k: report["all"][k] for k in independent} == independent
    assert report["all"]["n"] == sum(independent.values()) == 60
    assert report["all"]["cost_fp1_fn4"] == 28
    assert report["all"]["false_negative_rate"] == 1 / 26
    assert report["all"]["false_positive_rate"] == 24 / 34
    assert report["all"]["precision"] == 25 / 49
    assert len(report["errors_by_day"]) == 25
    assert report["errors_by_day"][0]["day"] == 241
    for pair in (("prior=0", "prior>=1"), ("amount<=32", "amount>32")):
        assert sum(report["predefined_slices"][name]["n"] for name in pair) == 60
        for kind in independent:
            assert sum(report["predefined_slices"][name][kind] for name in pair) == independent[kind]

    # Plan mutation and accidental second write cannot silently replace evidence.
    altered = dict(plan, threshold=.5)
    bad_plan = temp / "altered.json"
    bad_plan.write_text(json.dumps(altered))
    rejected = subprocess.run([sys.executable, str(EXAMPLES / "classification_time_diagnostics.py"),
                               "evaluate", str(bad_plan), str(temp / "bad-report.json")],
                              capture_output=True, text=True, timeout=10)
    assert rejected.returncode == 1 and not rejected.stdout
    assert not (temp / "bad-report.json").exists()
    repeated = subprocess.run([sys.executable, str(EXAMPLES / "classification_time_diagnostics.py"),
                               "evaluate", str(plan_file), str(report_file)],
                              capture_output=True, text=True, timeout=10)
    assert repeated.returncode == 1 and not repeated.stdout
    print(json.dumps({"pretest_generated_rows": 240, "holdout_rows": 60,
                      "rejected_future_feature": "resolution_hours",
                      "invalid_rule_validation_accuracy": 1.0,
                      "test_confusion": independent, "test_cost": 28,
                      "predefined_slices": list(report["predefined_slices"]),
                      "tampered_plan_and_overwrite": "rejected"}, sort_keys=True))
