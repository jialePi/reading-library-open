def parse(text):
    raw = text.strip()
    if len(raw) != 6 or not set(raw) <= set("6789"):
        return None
    return list(map(int, raw))

print(parse(" 678978 "))
print(parse("678x978"))
