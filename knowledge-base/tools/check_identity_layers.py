"""Isolated deterministic session, CSRF and object-policy model."""

sessions = {"prelogin": {"user": None, "active": True}}
submissions = {7: ("alice", "math"), 8: ("bob", "history")}
teacher_courses = {"pat": {"math"}, "other_teacher": {"history"}}


def login(old_id, new_id, user):
    sessions[old_id]["active"] = False
    sessions[new_id] = {"user": user, "active": True, "csrf": "csrf-" + new_id}


def principal(sid):
    row = sessions.get(sid)
    return row["user"] if row and row["active"] else None


def may_read(sid, submission_id):
    user = principal(sid)
    if not user:
        return False
    owner, course = submissions[submission_id]
    return user == owner or course in teacher_courses.get(user, set())


def may_write_draft(sid, submission_id, csrf):
    user = principal(sid)
    return bool(user and sessions[sid]["csrf"] == csrf and submissions[submission_id][0] == user)


login("prelogin", "alice-session", "alice")
sessions["bob-session"] = {"user": "bob", "active": True, "csrf": "csrf-bob"}
sessions["pat-session"] = {"user": "pat", "active": True, "csrf": "csrf-pat"}
assert principal("prelogin") is None
assert may_read("alice-session", 7)
assert not may_read("bob-session", 7)
assert may_read("pat-session", 7)
assert not may_read("pat-session", 8)
assert not may_write_draft("alice-session", 7, "")
assert may_write_draft("alice-session", 7, "csrf-alice-session")
assert not may_write_draft("bob-session", 7, "csrf-bob")
sessions["alice-session"]["active"] = False
assert not may_read("alice-session", 7)
assert not may_write_draft("alice-session", 7, "csrf-alice-session")
print("SEC-IDENTITY: session lifecycle, CSRF and object policy checks passed")
