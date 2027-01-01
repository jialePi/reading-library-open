"""Self-owned synthetic evidence and regression example for SEC-ASSESS."""

from hashlib import sha256


objects = {7: ("alice", "A synthetic submission"), 8: ("bob", "B synthetic submission")}


def read_v1(actor, object_id):
    return objects[object_id][1]  # deliberate missing authorization in owned fixture


def read_v2(actor, object_id):
    owner, content = objects[object_id]
    return content if owner == actor else "DENIED"


cases = [("bob", 7, "DENIED"), ("alice", 7, "A synthetic submission"), ("bob", 8, "B synthetic submission")]


def evidence(reader, version):
    return [dict(actor=actor, object_id=oid, expected=expected, observed=(got := reader(actor, oid)),
                 version=version, digest=sha256(got.encode()).hexdigest())
            for actor, oid, expected in cases]


before = evidence(read_v1, "v1")
after = evidence(read_v2, "v2")
assert before[0]["observed"] == "A synthetic submission" and before[0]["expected"] == "DENIED"
assert all(row["observed"] == row["expected"] for row in before[1:])
assert all(row["observed"] == row["expected"] for row in after)
assert len({row["actor"] for row in after}) == 2
assert all(set(row) >= {"actor", "object_id", "expected", "observed", "version", "digest"} for row in after)
assert not all(row["observed"] == row["expected"] for row in evidence(lambda actor, oid: "DENIED", "bad-fix"))
print("SEC-ASSESS: synthetic finding, controls, regression and weak-fix rejection passed")
