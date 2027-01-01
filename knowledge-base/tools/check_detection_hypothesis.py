"""Synthetic, non-network detection traces for SEC-DETECT."""


def detect(events, now, actor, window=60, threshold=3):
    ids = set()
    for event in events:
        if not {"time", "actor", "object", "decision", "request_id"} <= event.keys():
            continue  # absent fields mean this event cannot substantiate the claim
        if event["actor"] == actor and event["decision"] == "DENIED" and now - window < event["time"] <= now:
            ids.add(event["object"])
    return len(ids) >= threshold


def event(t, actor, obj, decision, req):
    return {"time": t, "actor": actor, "object": obj, "decision": decision, "request_id": req}


rapid = [event(0, "A", 7, "DENIED", "a1"), event(10, "A", 8, "DENIED", "a2"), event(20, "A", 9, "DENIED", "a3")]
same = [event(t, "B", 7, "DENIED", f"b{i}") for i, t in enumerate((0, 10, 20))]
slow = [event(t, "C", i, "DENIED", f"c{i}") for i, t in enumerate((0, 80, 160))]
allowed = [event(t, "D", i, "ALLOW", f"d{i}") for i, t in enumerate((0, 10, 20))]
assert detect(rapid, 20, "A")
assert not detect(same, 20, "B")
assert not detect(slow, 160, "C")
assert not detect(allowed, 20, "D")
assert detect(rapid + [rapid[0]], 20, "A")  # duplicate delivery does not add a target
assert not detect(rapid, 60, "A")  # strict lower window boundary excludes t=0
assert not detect(rapid[:2] + [{"time": 20, "actor": "A", "decision": "DENIED"}], 20, "A")
print("SEC-DETECT: rapid, retry, slow, window, duplicate and missing-field traces passed")
