from datetime import datetime, timedelta, timezone
t = datetime(2026, 3, 31, 17, 30, tzinfo=timezone.utc)
east = t.astimezone(timezone(timedelta(hours=8)))
print(t.date(), east.date())
print(t.timestamp() == east.timestamp())
