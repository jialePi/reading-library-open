"""Finite model check plus shortest traces for the approval example."""

from itertools import product
from pathlib import Path
import importlib.util
import json
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
PROGRAM = ROOT / "examples/approval_state_machine.py"
spec = importlib.util.spec_from_file_location("approval_state_machine", PROGRAM)
model = importlib.util.module_from_spec(spec)
spec.loader.exec_module(model)


def main():
    users = (1, 2, 3)
    traces, transitions = model.explore(users)
    assert len(traces) == 3 ** len(users) == 27
    # Independent state construction: each user is neither, A-only, or A-and-B.
    all_safe = set()
    for labels in product((0, 1, 2), repeat=len(users)):
        a = frozenset(u for u, label in zip(users, labels) if label >= 1)
        b = frozenset(u for u, label in zip(users, labels) if label == 2)
        all_safe.add((a, b))
    assert set(traces) == all_safe
    enabled = 0
    disabled = 0
    for state in all_safe:
        for action in model.ACTIONS:
            for user in users:
                nxt = model.step(state, action, user, users)
                if nxt is None:
                    disabled += 1
                else:
                    enabled += 1
                    assert nxt in all_safe, (state, action, user, nxt)
    assert enabled == transitions

    for state, trace in traces.items():
        reconstructed = model.initial_state()
        for action, user in trace:
            reconstructed = model.step(reconstructed, action, user, users)
            assert reconstructed is not None and model.safe(reconstructed)
        assert reconstructed == state
    broken_grant = min(len(trace) + 1 for state, trace in traces.items()
                       for user in users
                       if not model.safe(model.unsafe_step(state, "grant_approve_unchecked", user)))
    broken_revoke = min(len(trace) + 1 for state, trace in traces.items()
                        for user in users
                        if not model.safe(model.unsafe_step(state, "revoke_submit_unchecked", user)))
    assert (broken_grant, broken_revoke) == (1, 3)
    assert model.step(model.initial_state(), "grant_approve", 1, users) is None
    approved = (frozenset({1}), frozenset({1}))
    assert model.step(approved, "revoke_submit", 1, users) is None
    for action, user in (("unknown", 1), ("grant_submit", 4)):
        try:
            model.step(model.initial_state(), action, user, users)
        except ValueError:
            pass
        else:
            raise AssertionError((action, user))
    result = subprocess.run([sys.executable, str(PROGRAM)], capture_output=True,
                            text=True, check=True)
    parsed = json.loads(result.stdout)
    assert parsed["reachable_states"] == 27 and parsed["enabled_transitions_scanned"] == enabled
    print(json.dumps({"all_safe_states": len(all_safe), "enabled_transitions": enabled,
                      "disabled_transitions": disabled,
                      "bad_grant_shortest_steps": broken_grant,
                      "bad_revoke_shortest_steps": broken_revoke}))


if __name__ == "__main__":
    main()
