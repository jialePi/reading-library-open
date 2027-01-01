"""A finite key-and-door planning problem with UCS and consistent A* heuristics."""

from __future__ import annotations

import heapq
import json
from dataclasses import dataclass
from itertools import count


State = tuple[int, int, bool]  # row, column, has_key
MOVES = (("U", -1, 0), ("D", 1, 0), ("L", 0, -1), ("R", 0, 1))
SAMPLE = ("S.D.G", ".###.", ".K..#", ".....", ".....")


@dataclass(frozen=True)
class PlanNode:
    state: State
    cost: int
    previous: int | None
    action: str | None


class KeyGrid:
    def __init__(self, lines: tuple[str, ...] | list[str]):
        if not lines or not lines[0] or any(len(line) != len(lines[0]) for line in lines):
            raise ValueError("grid must be a nonempty rectangle")
        if any(char not in "SGKD.#2" for line in lines for char in line):
            raise ValueError("unexpected cell")
        self.lines = tuple(lines)
        markers = {}
        for marker in "SGK":
            positions = [(r, c) for r, line in enumerate(lines) for c, value in enumerate(line) if value == marker]
            if len(positions) != 1:
                raise ValueError(f"grid needs exactly one {marker}")
            markers[marker] = positions[0]
        self.start, self.goal, self.key = (markers[marker] for marker in "SGK")

    @staticmethod
    def distance(a: tuple[int, int], b: tuple[int, int]) -> int:
        return abs(a[0] - b[0]) + abs(a[1] - b[1])

    def heuristic(self, state: State, mode: str) -> int:
        point = state[:2]
        if mode == "zero":
            return 0
        if mode == "position":
            return self.distance(point, self.goal)
        if mode == "key":
            if state[2]:
                return self.distance(point, self.goal)
            return self.distance(point, self.key) + self.distance(self.key, self.goal)
        raise ValueError("unknown heuristic mode")

    def goal_test(self, state: State) -> bool:
        return state[:2] == self.goal and state[2]

    def successors(self, state: State) -> list[tuple[str, State, int]]:
        row, col, has_key = state
        result = []
        for action, dr, dc in MOVES:
            nr, nc = row + dr, col + dc
            if not (0 <= nr < len(self.lines) and 0 <= nc < len(self.lines[0])):
                continue
            cell = self.lines[nr][nc]
            if cell == "#" or (cell == "D" and not has_key):
                continue
            result.append((action, (nr, nc, has_key or cell == "K"), 2 if cell == "2" else 1))
        return result

    def check_heuristic(self, mode: str) -> dict[str, int]:
        """Check the finite grid's goal-zero and every legal local consistency inequality."""
        states = [(r, c, has_key) for r, line in enumerate(self.lines)
                  for c, cell in enumerate(line) if cell != "#" for has_key in (False, True)
                  if not (cell == "D" and not has_key)]
        edges = 0
        for state in states:
            h = self.heuristic(state, mode)
            if h < 0 or (self.goal_test(state) and h != 0):
                raise ValueError("heuristic negative or nonzero at goal")
            for _, nxt, cost in self.successors(state):
                edges += 1
                if h > cost + self.heuristic(nxt, mode):
                    raise ValueError("heuristic is inconsistent on an edge")
        return {"states_checked": len(states), "edges_checked": edges}

    def solve(self, mode: str = "key") -> dict | None:
        self.check_heuristic(mode)
        start: State = (*self.start, False)
        nodes = [PlanNode(start, 0, None, None)]
        serial = count()
        queue = [(self.heuristic(start, mode), next(serial), 0)]
        best_g = {start: 0}
        expanded_at: dict[State, int] = {}
        expanded, reopened = 0, 0
        while queue:
            _, _, index = heapq.heappop(queue)
            node = nodes[index]
            if node.cost != best_g[node.state] or expanded_at.get(node.state, float("inf")) <= node.cost:
                continue
            if node.state in expanded_at:
                reopened += 1
            expanded_at[node.state] = node.cost
            expanded += 1
            if self.goal_test(node.state):
                states, actions = [], []
                while index is not None:
                    part = nodes[index]
                    states.append(part.state)
                    if part.action is not None:
                        actions.append(part.action)
                    index = part.previous
                return {
                    "cost": node.cost,
                    "actions": list(reversed(actions)),
                    "states": list(reversed(states)),
                    "expanded": expanded,
                    "reopened": reopened,
                }
            for action, nxt, cost in self.successors(node.state):
                candidate = node.cost + cost
                if candidate < best_g.get(nxt, float("inf")):
                    best_g[nxt] = candidate
                    nodes.append(PlanNode(nxt, candidate, index, action))
                    heapq.heappush(queue, (
                        candidate + self.heuristic(nxt, mode), next(serial), len(nodes) - 1
                    ))
        return None


def main() -> None:
    grid = KeyGrid(SAMPLE)
    print(json.dumps({
        "grid": SAMPLE,
        "goal": "arrive at G carrying the key",
        "heuristic_checks": {mode: grid.check_heuristic(mode) for mode in ("zero", "position", "key")},
        "ucs": grid.solve("zero"),
        "astar_position": grid.solve("position"),
        "astar_key": grid.solve("key"),
    }, indent=2))


if __name__ == "__main__":
    main()
