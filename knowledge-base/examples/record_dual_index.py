"""Small in-memory record directory: ID lookup plus ordered score range.

The sorted list is deliberately O(n) to update; it is not a balanced tree.
"""

from bisect import bisect_left, bisect_right, insort
import json


MAX_ID = 1_000_000_000


class RecordIndex:
    def __init__(self):
        self._by_id = {}
        self._ordered = []  # (score, id), both ascending
        self.shifted_entries = 0  # conceptual list elements crossed by writes

    @staticmethod
    def _check_id(record_id):
        if type(record_id) is not int or not 1 <= record_id <= MAX_ID:
            raise ValueError("id must be an integer in 1..1000000000")

    @staticmethod
    def _check_score(score):
        if type(score) is not int or not 0 <= score <= 100:
            raise ValueError("score must be an integer in 0..100")

    def get(self, record_id):
        self._check_id(record_id)
        return self._by_id.get(record_id)

    def _remove_ordered(self, pair):
        position = bisect_left(self._ordered, pair)
        if position == len(self._ordered) or self._ordered[position] != pair:
            raise AssertionError("secondary index is stale")
        self.shifted_entries += len(self._ordered) - position - 1
        self._ordered.pop(position)

    def upsert(self, record_id, score):
        self._check_id(record_id)
        self._check_score(score)
        old = self._by_id.get(record_id)
        if old == score:
            return "unchanged"
        if old is not None:
            self._remove_ordered((old, record_id))
        pair = (score, record_id)
        position = bisect_left(self._ordered, pair)
        self.shifted_entries += len(self._ordered) - position
        insort(self._ordered, pair)
        self._by_id[record_id] = score
        return "inserted" if old is None else "updated"

    def delete(self, record_id):
        self._check_id(record_id)
        old = self._by_id.get(record_id)
        if old is None:
            return False
        self._remove_ordered((old, record_id))
        del self._by_id[record_id]
        return True

    def range_scores(self, low, high):
        self._check_score(low)
        self._check_score(high)
        if low > high:
            raise ValueError("low exceeds high")
        start = bisect_left(self._ordered, (low, 0))
        end = bisect_right(self._ordered, (high, MAX_ID + 1))
        return [(record_id, score) for score, record_id in self._ordered[start:end]]

    def check_invariant(self):
        """Debug-only O(n log n) reference check; not part of operation costs."""
        expected = sorted((score, record_id) for record_id, score in self._by_id.items())
        if self._ordered != expected:
            raise AssertionError("ID and sorted views disagree")


def example():
    index = RecordIndex()
    for record_id, score in ((11, 70), (16, 85), (21, 85), (31, 60)):
        index.upsert(record_id, score)
    before = index.range_scores(70, 85)
    index.upsert(11, 90)
    after_update = index.range_scores(70, 85)
    index.delete(16)
    index.upsert(26, 85)
    after_delete_insert = index.range_scores(70, 85)
    index.check_invariant()
    return {"before": before, "after_update": after_update,
            "after_delete_insert": after_delete_insert,
            "id_11_score": index.get(11),
            "ordered_final": index._ordered,
            "shifted_entries_in_trace": index.shifted_entries}


if __name__ == "__main__":
    print(json.dumps(example(), ensure_ascii=False, indent=2))
