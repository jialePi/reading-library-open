"""Independent finite-state oracle and action replay for the key/door A* lesson."""

import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROGRAM = ROOT / "examples/key_grid_astar.py"
SAVED = ROOT / "index/key-grid-astar-results.json"
spec = importlib.util.spec_from_file_location("key_grid_astar", PROGRAM)
module = importlib.util.module_from_spec(spec)
assert spec and spec.loader
sys.modules[spec.name] = module
spec.loader.exec_module(module)


def locate(lines, marker):
    return next((r, c) for r, line in enumerate(lines) for c, char in enumerate(line) if char == marker)


def transitions(lines, state):
    r, c, has_key = state
    result = []
    for action, dr, dc in (("U", -1, 0), ("D", 1, 0), ("L", 0, -1), ("R", 0, 1)):
        nr, nc = r + dr, c + dc
        if 0 <= nr < len(lines) and 0 <= nc < len(lines[0]):
            cell = lines[nr][nc]
            if cell != "#" and not (cell == "D" and not has_key):
                result.append((action, (nr, nc, has_key or cell == "K"), 2 if cell == "2" else 1))
    return result


def reference_cost(lines):
    start = (*locate(lines, "S"), False)
    goal = locate(lines, "G")
    states = [(r, c, has_key) for r, line in enumerate(lines)
              for c, char in enumerate(line) if char not in "#D" for has_key in (False, True)]
    states.extend((r, c, True) for r, line in enumerate(lines) for c, char in enumerate(line) if char == "D")
    distance = {start: 0}
    for _ in range(len(states) - 1):
        changed = False
        for state in states:
            if state not in distance:
                continue
            for _, nxt, weight in transitions(lines, state):
                candidate = distance[state] + weight
                if candidate < distance.get(nxt, float("inf")):
                    distance[nxt] = candidate
                    changed = True
        if not changed:
            break
    return distance.get((*goal, True))


def check_witness(lines, result, expected):
    if expected is None:
        assert result is None
        return
    assert result and result["cost"] == expected
    actions, states = result["actions"], [tuple(state) for state in result["states"]]
    assert len(states) == len(actions) + 1
    assert states[0] == (*locate(lines, "S"), False)
    assert states[-1] == (*locate(lines, "G"), True)
    total = 0
    for before, action, after in zip(states, actions, states[1:]):
        matches = [(nxt, weight) for move, nxt, weight in transitions(lines, before) if move == action]
        assert len(matches) == 1 and matches[0][0] == after
        total += matches[0][1]
    assert total == result["cost"]


def random_grid(rng):
    cells = ["."] * 16
    start, goal, key = rng.sample(range(16), 3)
    for index in range(16):
        if index not in (start, goal, key):
            cells[index] = rng.choices([".", "#", "D", "2"], weights=[7, 2, 1, 2])[0]
    for index, symbol in ((start, "S"), (goal, "G"), (key, "K")):
        cells[index] = symbol
    return tuple("".join(cells[4 * r:4 * r + 4]) for r in range(4))


def main():
    fresh = json.loads(subprocess.check_output([sys.executable, str(PROGRAM)], cwd=ROOT))
    if SAVED.exists():
        assert fresh == json.loads(SAVED.read_text(encoding="utf-8"))
        print("PASS local reference", SAVED.name)
    lines = tuple(fresh["grid"])
    assert reference_cost(lines) == 10
    assert [fresh[name]["expanded"] for name in ("ucs", "astar_position", "astar_key")] == [36, 25, 20]
    for name in ("ucs", "astar_position", "astar_key"):
        check_witness(lines, fresh[name], 10)
        assert fresh[name]["reopened"] == 0
    assert tuple(fresh["astar_key"]["states"][0]) == (0, 0, False)
    assert (0, 0, True) in [tuple(state) for state in fresh["astar_key"]["states"]]
    assert fresh["heuristic_checks"]["key"] == {"states_checked": 41, "edges_checked": 104}
    rng = random.Random(20261024)
    for _ in range(700):
        scenario = random_grid(rng)
        grid = module.KeyGrid(scenario)
        expected = reference_cost(scenario)
        for mode in ("zero", "position", "key"):
            grid.check_heuristic(mode)
            check_witness(scenario, grid.solve(mode), expected)
    for invalid in ((), ("S.G",), ("S.G", "K..#"), ("S?G", ".K."), ("SSG", ".K.")):
        try:
            module.KeyGrid(invalid)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid grid accepted")
    print("PASS: 700 finite key/door maps × UCS/position/key A*, independent Bellman-Ford costs and action replay; sample state distinction and heuristic checks")


if __name__ == "__main__":
    main()
