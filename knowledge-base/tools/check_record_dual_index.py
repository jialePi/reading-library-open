"""Compare mixed update/range traces with an independent plain-map oracle."""

import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
from record_dual_index import RecordIndex, example


def oracle_range(records, low, high):
    return [(record_id, score) for score, record_id in
            sorted((score, record_id) for record_id, score in records.items()
                   if low <= score <= high)]


def main():
    expected_example = {
        "before": [(11, 70), (16, 85), (21, 85)],
        "after_update": [(16, 85), (21, 85)],
        "after_delete_insert": [(21, 85), (26, 85)],
        "id_11_score": 90,
        "ordered_final": [(60, 31), (85, 21), (85, 26), (90, 11)],
        "shifted_entries_in_trace": 8,
    }
    assert example() == expected_example

    index = RecordIndex()
    oracle = {}
    rng = random.Random(20261024)
    for _ in range(3000):
        record_id = rng.randrange(1, 51)
        if rng.randrange(4) == 0:
            assert index.delete(record_id) == (record_id in oracle)
            oracle.pop(record_id, None)
        else:
            score = rng.randrange(0, 101)
            old = oracle.get(record_id)
            expected_action = "inserted" if old is None else "unchanged" if old == score else "updated"
            assert index.upsert(record_id, score) == expected_action
            oracle[record_id] = score
        low, high = sorted((rng.randrange(0, 101), rng.randrange(0, 101)))
        assert index.range_scores(low, high) == oracle_range(oracle, low, high)
        for checked_id in range(1, 51):
            assert index.get(checked_id) == oracle.get(checked_id)
        index.check_invariant()

    # Hundreds of duplicate scores preserve deterministic (score,id) order.
    duplicate = RecordIndex()
    for record_id in range(200, 0, -1):
        duplicate.upsert(record_id, 85)
    assert duplicate.range_scores(85, 85) == [(i, 85) for i in range(1, 201)]
    duplicate.upsert(50, 0)
    assert duplicate.range_scores(85, 85) == [(i, 85) for i in range(1, 201) if i != 50]
    duplicate.upsert(50, 85)
    duplicate.check_invariant()

    # One update really may cross n entries; binary search does not make writes O(log n).
    shifted = RecordIndex()
    for record_id in range(2, 1002):
        shifted.upsert(record_id, 0)
    shifted.upsert(1, 0)
    assert shifted.shifted_entries == 1000

    for bad_id in (0, -1, True, 1.5, 1_000_000_001):
        try:
            index.upsert(bad_id, 50)
            raise AssertionError("bad id accepted")
        except ValueError:
            pass
    for bad_score in (-1, 101, True, 5.5):
        try:
            index.upsert(1, bad_score)
            raise AssertionError("bad score accepted")
        except ValueError:
            pass
    try:
        index.range_scores(70, 60)
        raise AssertionError("reversed range accepted")
    except ValueError:
        pass
    print("PASS record dual index: fixed trace, 3000 mixed operations, duplicate scores, "
          "linear-write witness and input errors")


if __name__ == "__main__":
    main()
