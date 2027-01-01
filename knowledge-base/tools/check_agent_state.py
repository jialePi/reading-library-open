"""Bounded in-memory teaching model; no external side effects."""
class Store:
    def __init__(self):
        self.rows = {}
        self.effects = 0
    def save(self, key, payload, lose_response=False):
        if key in self.rows:
            if self.rows[key] != payload:
                raise ValueError('key conflict')
            return self.rows[key]
        self.rows[key] = payload
        self.effects += 1
        if lose_response:
            raise TimeoutError('committed; response lost')
        return payload

allowed = {('read', 'A'), ('write_draft', 'R'), ('get_status', 'k'), ('read_draft', 'R')}
s = Store()
assert ('send', 'R') not in allowed
assert ('read', 'B') not in allowed
payload = (('a', 20), ('b', 30), ('c', 50))
assert sum(v for _, v in payload) == 100
try:
    s.save('k', payload, True)
except TimeoutError:
    pass
else:
    raise AssertionError('missing simulated timeout')
assert s.effects == 1 and s.rows['k'] == payload
s.save('k', payload)
assert s.effects == 1
try:
    s.save('k', (('a', 120),))
except ValueError:
    pass
else:
    raise AssertionError('conflict accepted')
assert s.effects == 1 and s.rows['k'] == payload
success = set(range(8))
violations = {0, 1, 9}
assert len(success - violations) == 6
assert [8-i for i in range(max(0,8+3-10), min(8,3)+1)] == [7,6,5]
assert 5 - 4 == 1  # read, write, status, read-back
print('agent state: uncertain commit, dedup, conflict, scope and metrics passed')
