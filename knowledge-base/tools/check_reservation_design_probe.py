"""Verify multi-connection invariants and independent capacity arithmetic."""

import json
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
import reservation_design_probe as design


def check():
    result = design.probe()
    trial = result["multi_connection_trial"]
    assert trial["requests"] == trial["confirmed"] + trial["sold_out"] == 120
    assert (trial["confirmed"], trial["sold_out"], trial["outbox"]) == (100, 20, 100)
    assert trial["duplicate_retries"] == 24 and trial["fault_before_outbox_rolled_back"]
    assert trial["local_trial_p95_ms"] >= 0  # Observation, never used as the 116-RPS SLO.
    c = result["capacity_model"]
    write_ops = 116 * .2 * 2
    read_rps = 116 * .8
    assert math.isclose(write_ops, 46.4)
    assert c["single_copy_healthy"]["db_operations_per_second"] == round(
        write_ops + .25 * read_rps, 1) == 69.6
    assert c["single_copy_one_shard_failed"]["db_operations_per_second"] == round(
        write_ops + .50 * read_rps, 1) == 92.8
    assert c["no_cache"]["db_operations_per_second"] == 139.2
    assert c["single_copy_one_shard_failed"]["rejected_operations"] == round(
        (92.8 - 80) * 900 - 800, 1) == 10720
    assert c["single_copy_one_shard_failed"]["first_rejection_second"] == 63
    assert c["no_cache"]["rejected_operations"] == round(
        (139.2 - 80) * 900 - 800, 1) == 52480
    assert c["replicated_one_copy_failed"]["rejected_operations"] == 0
    assert c["replicated_if_db_only_40_ops_per_second"]["rejected_operations"] == round(
        (69.6 - 40) * 900 - 800, 1) == 25840
    assert c["single_copy_one_shard_failed"]["backlog_clearance_seconds_at_capacity"] == 10
    for bad in (-.1, 1.1):
        try:
            design.capacity_model(bad)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid cache hit rate accepted")
    print(json.dumps({"multi_connection_confirmed": 100,
                      "multi_connection_sold_out": 20,
                      "multi_connection_outbox": 100,
                      "single_copy_failure_db_ops_per_s": 92.8,
                      "single_copy_failure_rejected_ops_15min": 10720,
                      "replicated_failure_rejected_ops_15min": 0,
                      "local_trial_p95_ms": trial["local_trial_p95_ms"]}, sort_keys=True))


if __name__ == "__main__":
    check()
