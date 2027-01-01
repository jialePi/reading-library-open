def audit(events):
    stack = []
    for i, item in enumerate(events, 1):
        if item[0] == "+":
            stack.append(item[1:])
        elif not stack or stack.pop() != item[1:]:
            return i
    return "pending" if stack else "ok"

print(audit(["+A", "+B", "-A", "-B"]))
print(audit(["+A", "+B", "-B", "-A"]))
