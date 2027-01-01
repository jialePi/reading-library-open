"""Bounded FIFO queue example: reject overflow instead of losing old tickets."""

from collections import deque


def process_tickets(initial: list[str], arrivals: list[str], capacity: int) -> tuple[list[str], list[str]]:
    """Serve one initial ticket, admit arrivals, then drain the queue.

    Return (served, rejected). Capacity is a positive maximum waiting count.
    """
    if capacity < 1 or len(initial) > capacity:
        raise ValueError("invalid capacity or initial backlog")
    waiting = deque(initial)
    served = []
    rejected = []
    if waiting:
        served.append(waiting.popleft())
    for ticket in arrivals:
        if len(waiting) < capacity:
            waiting.append(ticket)
        else:
            rejected.append(ticket)
    while waiting:
        served.append(waiting.popleft())
    return served, rejected


if __name__ == "__main__":
    print(process_tickets(["A", "B"], ["C", "D"], 2))
