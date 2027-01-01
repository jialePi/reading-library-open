needs = {"symbol": {"values"}, "calendar": {"time", "zone"}}
chosen = ["symbol", "calendar"]
required = set().union(*(needs[k] for k in chosen))
print(sorted(required - {"values", "time"}))
