import socket, select
payload=b'ABCDEFG';offset=0;accepted=b''
for event in [3,None,2,2]:
    if event is not None:
        accepted+=payload[offset:offset+event];offset+=event
    assert accepted+payload[offset:]==payload
assert accepted==payload and offset==7
assert (60/(10-1))==60/9
assert 7+3>8
# Keep both endpoints explicitly owned and closed.
a,b=socket.socketpair()
try:
    a.settimeout(2);b.settimeout(2)
    a.sendall(b'ABC');a.shutdown(socket.SHUT_WR)
    assert b.recv(1)==b'A'
    tail=b''
    while True:
        part=b.recv(32)
        if not part:break
        tail+=part
    assert tail==b'BC'
    b.sendall(b'R');assert a.recv(1)==b'R'
finally:a.close();b.close()
a,b=socket.socketpair()
try:
    b.setblocking(False);a.sendall(b'X')
    assert select.select([b],[],[],2)[0]
    assert b.recv(8)==b'X'
    try:b.recv(8)
    except BlockingIOError:pass
    else:raise AssertionError('expected EAGAIN after consuming readiness')
finally:a.close();b.close()
with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as rx, socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as tx:
    rx.bind(('127.0.0.1',0));rx.settimeout(2)
    for data in [b'ABCDE',b'XY',b'',b'Z']:tx.sendto(data,rx.getsockname())
    data,anc,flags,addr=rx.recvmsg(3)
    assert data==b'ABC' and flags & socket.MSG_TRUNC
    assert rx.recvfrom(32)[0]==b'XY'
    assert rx.recvfrom(32)[0]==b''
    assert rx.recvfrom(32)[0]==b'Z'
print('partial-write model, stream EOF/readiness and UDP boundary checks passed')
