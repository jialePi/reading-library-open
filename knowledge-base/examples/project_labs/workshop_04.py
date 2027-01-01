payload = "红".encode("utf-8")
wire = bytes([len(payload)]) + payload + bytes([1]) + b"B"
buf = bytearray()
for part in (wire[:2], wire[2:]):
    buf.extend(part)
    while buf and len(buf) >= buf[0] + 1:
        n = buf[0]
        print(buf[1:n+1].decode("utf-8"))
        del buf[:n+1]
print(len(buf))
