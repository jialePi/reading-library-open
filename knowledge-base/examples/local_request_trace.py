"""A bounded IPv4 loopback probe that records the first failed request stage.

The program does not send external requests. The caller supplies a local server
and may supply a test trust file for an ephemeral HTTPS certificate.
"""

import http.client
import socket
import ssl
from typing import Callable


Resolver = Callable[..., list]


def probe(
    host: str,
    port: int,
    path: str = "/ok",
    *,
    https: bool = False,
    trust_file: str | None = None,
    resolver: Resolver = socket.getaddrinfo,
) -> dict:
    result = {
        "lookup_ok": False,
        "address": None,
        "tcp_ok": False,
        "tls_ok": None if not https else False,
        "http_status": None,
        "body": None,
        "failed_stage": None,
        "error_type": None,
    }

    try:
        # IPv4 is chosen for a deterministic 127.0.0.1 teaching server.
        addresses = resolver(host, port, socket.AF_INET, socket.SOCK_STREAM)
        address = addresses[0][4][0]
        result["lookup_ok"] = True
        result["address"] = address
    except (socket.gaierror, IndexError):
        result["failed_stage"] = "name_lookup"
        result["error_type"] = "gaierror"
        return result

    try:
        wire = socket.create_connection((address, port), timeout=2)
        result["tcp_ok"] = True
    except OSError as exc:
        result["failed_stage"] = "tcp_connect"
        result["error_type"] = type(exc).__name__
        return result

    if https:
        try:
            context = ssl.create_default_context(cafile=trust_file)
            wire = context.wrap_socket(wire, server_hostname=host)
            result["tls_ok"] = True
        except ssl.SSLError as exc:
            wire.close()
            result["failed_stage"] = "tls_handshake"
            result["error_type"] = type(exc).__name__
            return result

    connection = http.client.HTTPConnection(host, port, timeout=2)
    connection.sock = wire
    try:
        connection.request("GET", path, headers={"Host": host})
        response = connection.getresponse()
        result["http_status"] = response.status
        result["body"] = response.read()
    except (OSError, http.client.HTTPException) as exc:
        result["failed_stage"] = "http_exchange"
        result["error_type"] = type(exc).__name__
    finally:
        connection.close()
    return result
