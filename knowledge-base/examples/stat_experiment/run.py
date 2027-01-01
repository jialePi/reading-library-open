"""Exact one-sided randomization test for a sharp no-effect null; teaching data."""
from fractions import Fraction
from itertools import combinations
from pathlib import Path
import hashlib
import json


def analyze(rows, treated):
    ids = [row['id'] for row in rows]
    if len(ids) < 2 or len(ids) != len(set(ids)) or not 0 < len(treated) < len(ids):
        raise ValueError('unique units and two nonempty groups required')
    if len(treated) != len(set(treated)) or not set(treated).issubset(ids):
        raise ValueError('invalid treatment assignment')
    if any(type(row['outcome']) is not int or row['outcome'] not in (0, 1) for row in rows):
        raise ValueError('binary outcomes required')
    outcome = {row['id']: row['outcome'] for row in rows}
    n_t = len(treated)

    def difference(group):
        group = set(group)
        return (sum(outcome[i] for i in group) / Fraction(n_t)
                - sum(outcome[i] for i in ids if i not in group)
                / Fraction(len(ids)-n_t))

    observed = difference(treated)
    all_stats = [difference(group) for group in combinations(ids, n_t)]
    extreme = sum(value >= observed for value in all_stats)
    return {'treated_successes': sum(outcome[i] for i in treated),
            'control_successes': sum(outcome[i] for i in ids if i not in treated),
            'treated_n': n_t, 'control_n': len(ids)-n_t,
            'difference': str(observed), 'extreme_assignments': extreme,
            'possible_assignments': len(all_stats),
            'one_sided_sharp_null_p': str(Fraction(extreme, len(all_stats)))}


def run():
    path = Path(__file__).with_name('observations.json')
    raw = path.read_bytes()
    spec = json.loads(raw)
    return {'input_sha256': hashlib.sha256(raw).hexdigest(),
            'question': 'Does the assigned treatment raise the six volunteers task-completion proportion?',
            'null': 'For every one of these six units, the outcome would be identical under either assignment.',
            'scope': 'Complete randomization among these six volunteers only; no external sampling claim.',
            'result': analyze(spec['rows'], spec['assigned_treatment'])}


if __name__ == '__main__':
    print(json.dumps(run(), ensure_ascii=False, indent=2))
