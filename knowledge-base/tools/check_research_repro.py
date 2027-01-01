"""Tiny reproducibility-manifest exercise; not a real research artifact audit."""

import hashlib
import json
import platform
import random
import tempfile
from pathlib import Path


def run(data_path, manifest):
    raw = data_path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != manifest["data_sha256"]:
        raise ValueError("data snapshot changed")
    values = json.loads(raw)
    rng = random.Random(manifest["seed"])
    rng.shuffle(values)
    return {"order": values, "sum": sum(values)}


with tempfile.TemporaryDirectory(prefix="kb-repro-") as td:
    path = Path(td) / "data.json"
    path.write_text(json.dumps([2, 4, 6]), encoding="utf-8")
    manifest = {
        "data_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "seed": 7,
        "python": platform.python_version(),
        "method": "shuffle_then_sum_v1",
    }
    first = run(path, manifest)
    second = run(path, manifest)
    assert first == second and first["sum"] == 12
    path.write_text(json.dumps([2, 4, 8]), encoding="utf-8")
    try:
        run(path, manifest)
    except ValueError:
        pass
    else:
        raise AssertionError("modified data accepted")
print("WRITE-REPRO: manifest rerun and changed-data rejection passed")
