"""Integer millisecond traces for M15. No sockets or wall-clock assumptions."""


def relay(first, second, propagation):
    """Two store-and-forward links, input packets ready at t=0."""
    source_free = relay_free = 0
    result = []
    for send1, send2 in zip(first, second, strict=True):
        source_free += send1
        at_relay = source_free + propagation[0]
        relay_free = max(at_relay, relay_free) + send2
        result.append(relay_free + propagation[1])
    return result


def transmit(generated, window, send, feedback):
    rows = []
    for i, ready in enumerate(generated):
        link = rows[-1][1] if i else 0
        credit = rows[i-window][2] if i >= window else 0
        start = max(ready, link, credit)
        rows.append((start, start + send, start + send + feedback))
    # Independent tick-by-tick reconstruction: process completions before new starts.
    starts = []
    occupied_until = 0
    releases = []
    for t in range(rows[-1][2] + 1):
        releases = [end for end in releases if end > t]
        i = len(starts)
        if i == len(generated):
            break
        if t >= generated[i] and t >= occupied_until and len(releases) < window:
            starts.append(t)
            occupied_until = t + send
            releases.append(occupied_until + feedback)
    assert starts == [row[0] for row in rows]
    return rows


def play(generated, copies, delay, dependent=False):
    first = {}
    for at, block in copies:
        first[block] = min(at, first.get(block, at))
    ready = []
    for i in range(1, len(generated) + 1):
        # Each block in the exercises has at least one observed complete copy.
        if dependent and ready:
            ready.append(max(ready[-1], first[i]))
        else:
            ready.append(first[i])
    hit = [a <= g + delay for a, g in zip(ready, generated, strict=True)]
    return ready, sum(hit)


def limits(exchanges):
    """Closed bounds on B - A. Both directions must take nonnegative time."""
    low = max(reply - receive for _, _, reply, receive in exchanges)
    high = min(arrive - send for send, arrive, _, _ in exchanges)
    if low > high:
        raise ValueError("no fixed clock offset can satisfy these timestamps")
    for theta in (low, high):
        for a, b, c, d in exchanges:
            assert a <= b - theta <= c - theta <= d
    return low, high


def drills():
    assert relay([2]*3, [4]*3, (1, 2)) == [9, 13, 17]
    end = relay([4, 1, 2], [8, 2, 4], (2, 1))
    assert end == [15, 17, 21]
    print("三包到齐", end)
    assert relay([6, 1], [12, 2], (0, 0)) == [18, 20]
    assert relay([1, 6], [2, 12], (0, 0)) == [3, 19]

    burst = transmit([0]*7, 3, 2, 8)
    assert [start for start, _, _ in burst] == [0, 2, 4, 10, 12, 14, 20]
    print("起发、发完与确认", burst)
    for s, pause in [(3, 0), (1, 4)]:
        trace = transmit([0]*4, 3, s, 6)
        assert trace[3][0] - trace[2][1] == pause
    for w in range(1, 10):
        trace = transmit([0]*42, w, 1, 6)
        assert (trace[-1][1] == 42) == (w >= 7)

    copies = [(6, 1), (9, 2), (11, 1), (16, 4), (17, 3), (24, 3)]
    minimum = next(d for d in range(25) if play([0, 4, 8, 12], copies, d)[1] == 4)
    assert minimum == 9
    out_of_order = [(5, 2), (8, 3), (11, 1)]
    assert play([0, 3, 6], out_of_order, 5) == ([11, 5, 8], 2)
    assert play([0, 3, 6], out_of_order, 5, True) == ([11, 11, 11], 1)
    print("全部独立字幕按时所需的最小延后", minimum)

    lo, hi = limits([(100, 113, 117, 123), (150, 158, 161, 164)])
    assert (196-hi-180, 196-lo-180) == (8, 19)
    assert limits([(10, 18, 21, 23)]) == (-2, 8)
    for theta in (1, 6):
        forward, backward, latency = 18-theta-10, 23-(21-theta), 41-theta-30
        assert min(forward, backward, latency) >= 0
        assert (latency <= 7) == (theta == 6)
        print("偏移、去程、回程、字幕耗时", theta, forward, backward, latency)


def day30():
    generated = [20, 23, 26, 29, 32]
    rows = transmit(generated, 2, 2, 6)
    assert [s for s, _, _ in rows] == [20, 23, 28, 31, 36]
    arrivals = [27, 31, 35, 38, 43]
    low, high = limits([(0, 3, 5, 4)])
    for b, (_, finish, ack) in zip(arrivals, rows, strict=True):
        low = max(low, b-ack)
        high = min(high, b-finish)
    assert (low, high) == (1, 3)

    # Extremes cover continuous offsets too, since every delay decreases in theta.
    observed = []
    for theta in (low, high):
        delays = [b - theta - g for b, g in zip(arrivals, generated, strict=True)]
        observed.append(delays)
        print("偏移、各块耗时、迟到数", theta, delays, sum(t > 7 for t in delays))
    assert observed == [[6, 7, 8, 8, 10], [4, 5, 6, 6, 8]]
    assert max(map(max, observed)) == 10


if __name__ == "__main__":
    drills()
    day30()
