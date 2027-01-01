"""Two-byte lengths, scripted write capacity, and a real local byte stream."""

import socket


def pack(text):
    data = text.encode("utf-8")
    if not 1 <= len(data) <= 16:
        raise ValueError("bad length")
    return len(data).to_bytes(2, "big") + data


def transmit(data, capacities, send):
    offset = 0
    offsets = []
    for n in capacities:
        if n is not None:
            if not 1 <= n <= len(data) - offset:
                raise ValueError("invalid write progress")
            send(data[offset:offset + n])
            offset += n
        # None means to wait for the next event without discarding unsent data.
        offsets.append(offset)
    if offset != len(data):
        raise ValueError("incomplete send")
    return offsets


def decode(chunks):
    pending = bytearray()
    for chunk in chunks:
        for byte in chunk:
            pending.append(byte)
            if len(pending) < 2:
                continue
            length = int.from_bytes(pending[:2], "big")
            if not 1 <= length <= 16:
                raise ValueError("invalid length")
            if len(pending) == length + 2:
                message = pending[2:].decode("utf-8")
                pending.clear()
                yield message
    if pending:
        raise ValueError("truncated frame")


def split_at(data, mask):
    start = 0
    for index in range(1, len(data)):
        if mask & (1 << (index - 1)):
            yield data[start:index]
            start = index
    yield data[start:]


def check_frames():
    expected = ["书", "!"]
    wire = pack("书") + pack("!")
    assert wire == bytes.fromhex("00 03 e4 b9 a6 00 01 21")
    a, b = socket.socketpair()
    with a, b:
        a.settimeout(2)
        b.settimeout(2)
        offsets = transmit(wire, [2, None, 2, 3, 1], a.sendall)
        a.shutdown(socket.SHUT_WR)
        observed = b"".join(iter(lambda: b.recv(1), b""))
    print("send offsets", offsets, "wire", observed.hex())
    assert offsets == [2, 2, 4, 7, 8] and observed == wire
    chunks = [wire[:1], wire[1:3], wire[3:6], wire[6:]]
    assert list(decode(chunks)) == expected
    count = 1 << (len(wire) - 1)
    for mask in range(count):
        assert list(decode(split_at(wire, mask))) == expected

    # A complete frame must be delivered even before the next chunk is requested.
    def one_frame():
        yield wire[:5]
        raise AssertionError("decoder tried to read ahead")

    assert next(decode(one_frame())) == "书"
    assert list(decode([])) == []
    for data in [wire[:6], wire[:7], wire[:5] + b"\0\0", wire[:5] + b"\0\x11"]:
        stream = decode([data])
        assert next(stream) == "书"
        try:
            next(stream)
        except ValueError:
            pass
        else:
            raise AssertionError("accepted malformed trailing frame")
    print(f"{count} partitions OK, incomplete or invalid tails rejected")
