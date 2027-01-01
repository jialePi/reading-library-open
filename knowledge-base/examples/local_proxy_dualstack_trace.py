"""Small HTTP/1.1 probe showing each candidate address and an optional forward proxy.

Only the caller decides which host/port to request. The teaching check uses loopback
servers and an injected candidate order; this module does not query external DNS.
"""

import http.client
import socket
from typing import Callable


Resolver = Callable[..., list]


def trace_get(host: str, port: int, path: str = "/ok", *,
              proxy: tuple[str, int] | None = None,
              resolver: Resolver = socket.getaddrinfo) -> dict:
    if not path.startswith("/") or any(x in path for x in (" ", "\r", "\n")):
        raise ValueError("this teaching probe requires a simple absolute path")
    endpoint_host, endpoint_port = proxy if proxy is not None else (host, port)
    request_target = f"http://{host}:{port}{path}" if proxy else path
    result = {
        "mode": "proxy" if proxy else "direct",
        "lookup_host": endpoint_host,
        "request_target": request_target,
        "attempts": [],
        "tcp_ok": False,
        "http_status": None,
        "body": None,
        "proxy_outcome": None,
        "business_ok": False,
        "failed_stage": None,
        "error_type": None,
    }
    try:
        candidates = resolver(endpoint_host, endpoint_port, socket.AF_UNSPEC,
                              socket.SOCK_STREAM)
    except socket.gaierror as error:
        result["failed_stage"] = "endpoint_name_lookup"
        result["error_type"] = type(error).__name__
        return result
    if not candidates:
        result["failed_stage"] = "endpoint_name_lookup"
        result["error_type"] = "NoCandidates"
        return result

    wire = None
    for family, socktype, protocol, _canonname, sockaddr in candidates:
        attempt = {"family": socket.AddressFamily(family).name,
                   "address": sockaddr[0], "port": sockaddr[1],
                   "connected": False, "error_type": None}
        result["attempts"].append(attempt)
        candidate = None
        try:
            candidate = socket.socket(family, socktype, protocol)
            candidate.settimeout(2)
            candidate.connect(sockaddr)
        except OSError as error:
            attempt["error_type"] = type(error).__name__
            if candidate is not None:
                candidate.close()
            continue
        attempt["connected"] = True
        result["tcp_ok"] = True
        wire = candidate
        break
    if wire is None:
        result["failed_stage"] = "endpoint_tcp_connect"
        result["error_type"] = result["attempts"][-1]["error_type"]
        return result

    # The proxy receives an absolute-form target; the origin receives a path.
    host_header = f"{host}:{port}"
    request = (f"GET {request_target} HTTP/1.1\r\nHost: {host_header}\r\n"
               "Connection: close\r\n\r\n").encode("ascii")
    try:
        wire.sendall(request)
        response = http.client.HTTPResponse(wire)
        response.begin()
        result["http_status"] = response.status
        result["proxy_outcome"] = response.getheader("X-Lab-Proxy-Outcome")
        body = response.read(4097)
        if len(body) > 4096:
            raise ValueError("teaching response exceeds 4096 bytes")
        result["body"] = body
        result["business_ok"] = response.status == 200 and body == b"ready"
    except (OSError, http.client.HTTPException, ValueError) as error:
        result["failed_stage"] = "http_exchange"
        result["error_type"] = type(error).__name__
    finally:
        wire.close()
    return result
