record = {"summary": {"count": 1}}
def verify(keys, expected):
    value = record
    for key in keys:
        if not isinstance(value, dict) or key not in value:
            return "missing"
        value = value[key]
    return type(value) is type(expected) and value == expected

for path, target in [(("summary", "count"), 1),
                     (("summary", "count"), True), (("total",), 1)]:
    print(verify(path, target))
