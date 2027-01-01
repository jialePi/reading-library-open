"""Self-contained authorization and quota model for SEC-THREAT."""

submissions = {7: {"owner": "alice", "course": "math"}}
teachers = {"prof": {"math"}, "visitor": {"history"}}
success_audit = []


def read_submission(actor, submission_id):
    row = submissions[submission_id]
    allowed = actor == row["owner"] or row["course"] in teachers.get(actor, set())
    if not allowed:
        return "DENIED"
    success_audit.append((actor, submission_id))
    return "CONTENT"


assert read_submission("bob", 7) == "DENIED"
assert success_audit == []
assert read_submission("visitor", 7) == "DENIED"
assert success_audit == []
assert read_submission("alice", 7) == "CONTENT"
assert read_submission("prof", 7) == "CONTENT"
assert success_audit == [("alice", 7), ("prof", 7)]


def quota_accept(used, incoming, limit):
    return incoming >= 0 and used >= 0 and used + incoming <= limit


assert quota_accept(9, 1, 10)
assert not quota_accept(9, 2, 10)
assert not quota_accept(0, -1, 10)
print("SEC-THREAT: object authorization and quota boundary cases passed")
