"""Finite checker for a set-based approval safety invariant.

This enumeration supports, but cannot replace, the general induction proof.
"""

from collections import deque
import json


ACTIONS = ("grant_submit", "grant_approve", "revoke_approve", "revoke_submit")


def initial_state():
    return frozenset(), frozenset()  # Submitters A, approvers B.


def safe(state):
    submitters, approvers = state
    return approvers <= submitters


def step(state, action, user, universe):
    """Return successor or None when a guard is false."""
    submitters, approvers = state
    if user not in universe:
        raise ValueError("user outside universe")
    if action == "grant_submit":
        return submitters | {user}, approvers
    if action == "grant_approve":
        if user not in submitters:
            return None
        return submitters, approvers | {user}
    if action == "revoke_approve":
        return submitters, approvers - {user}
    if action == "revoke_submit":
        if user in approvers:
            return None
        return submitters - {user}, approvers
    raise ValueError("unknown action")


def explore(universe):
    """Breadth-first enumerate states for a finite declared universe."""
    users = tuple(universe)
    if len(set(users)) != len(users):
        raise ValueError("universe has duplicate users")
    first = initial_state()
    traces = {first: ()}
    queue = deque([first])
    transitions = 0
    while queue:
        state = queue.popleft()
        for action in ACTIONS:
            for user in users:
                successor = step(state, action, user, users)
                if successor is None:
                    continue
                transitions += 1
                if successor not in traces:
                    traces[successor] = traces[state] + ((action, user),)
                    queue.append(successor)
    return traces, transitions


def unsafe_step(state, action, user):
    """Two deliberately broken guards, used only to exhibit counterexamples."""
    submitters, approvers = state
    if action == "grant_approve_unchecked":
        return submitters, approvers | {user}
    if action == "revoke_submit_unchecked":
        return submitters - {user}, approvers
    raise ValueError("unknown broken action")


def main():
    traces, transitions = explore((1, 2, 3))
    assert all(safe(state) for state in traces)
    after_submit = step(initial_state(), "grant_submit", 1, (1, 2, 3))
    after_approve = step(after_submit, "grant_approve", 1, (1, 2, 3))
    assert step(after_approve, "revoke_submit", 1, (1, 2, 3)) is None
    assert not safe(unsafe_step(initial_state(), "grant_approve_unchecked", 1))
    assert not safe(unsafe_step(after_approve, "revoke_submit_unchecked", 1))
    print(json.dumps({"users": 3, "reachable_states": len(traces),
                      "enabled_transitions_scanned": transitions,
                      "unchecked_grant_counterexample_steps": 1,
                      "unchecked_revoke_counterexample_steps": 3}))


if __name__ == "__main__":
    main()
