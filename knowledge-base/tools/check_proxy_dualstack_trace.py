"""Real loopback connect attempts through IPv4/IPv6 and a bounded local proxy."""

import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import socket
import sys
from threading import Thread
from urllib.parse import urlsplit


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
from local_proxy_dualstack_trace import trace_get  # noqa: E402


class IPv6Server(ThreadingHTTPServer):
    address_family = socket.AF_INET6


origin_events = []


class OriginHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        origin_events.append(self.path)
        body = b"ready" if self.path == "/ok" else b"missing"
        self.send_response(200 if self.path == "/ok" else 404)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_args):
        pass


def proxy_handler(origin_port, events):
    class ProxyHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            url = urlsplit(self.path)
            if url.scheme != "http" or url.hostname != "service.invalid" or url.port != origin_port:
                self.reply(400, b"bad target", "rejected")
                return
            if url.path == "/cache":
                self.reply(200, b"ready", "cache-hit")
                return
            upstream = http.client.HTTPConnection("127.0.0.1", origin_port, timeout=2)
            try:
                upstream.request("GET", url.path or "/", headers={"Host": "service.invalid"})
                response = upstream.getresponse()
                body = response.read(4097)
                assert len(body) <= 4096
                self.reply(response.status, body, "forwarded")
            except (OSError, http.client.HTTPException):
                self.reply(503, b"upstream unavailable", "upstream-connect-failed")
            finally:
                upstream.close()

        def reply(self, status, body, outcome):
            # Record the proxy decision before the client can observe the response.
            events.append((self.path, outcome))
            self.send_response(status)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Lab-Proxy-Outcome", outcome)
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_args):
            pass

    return ProxyHandler


def start(server_type, address, handler):
    server = server_type((address, 0), handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread


def stop(server, thread):
    server.shutdown()
    server.server_close()
    thread.join(timeout=3)
    assert not thread.is_alive()


def ordered(port, first_family):
    ipv4 = (socket.AF_INET, socket.SOCK_STREAM, 0, "", ("127.0.0.1", port))
    ipv6 = (socket.AF_INET6, socket.SOCK_STREAM, 0, "", ("::1", port, 0, 0))
    candidates = (ipv6, ipv4) if first_family == socket.AF_INET6 else (ipv4, ipv6)
    return lambda *_args: list(candidates)


v4, v4_thread = start(ThreadingHTTPServer, "127.0.0.1", OriginHandler)
v4_port = v4.server_port
try:
    dual = trace_get("service.invalid", v4_port, resolver=ordered(v4_port, socket.AF_INET6))
    assert dual["business_ok"] and dual["failed_stage"] is None
    assert [(x["family"], x["connected"]) for x in dual["attempts"]] == [
        ("AF_INET6", False), ("AF_INET", True)]
    assert dual["request_target"] == "/ok"
    only_v6 = trace_get("service.invalid", v4_port,
                        resolver=lambda *_: ordered(v4_port, socket.AF_INET6)()[:1])
    assert only_v6["failed_stage"] == "endpoint_tcp_connect" and only_v6["http_status"] is None
    no_address = trace_get("service.invalid", v4_port, resolver=lambda *_: [])
    assert no_address["failed_stage"] == "endpoint_name_lookup"

    proxy_events = []
    proxy, proxy_thread = start(ThreadingHTTPServer, "127.0.0.1",
                                proxy_handler(v4_port, proxy_events))
    proxy_port = proxy.server_port
    try:
        forwarded = trace_get("service.invalid", v4_port, proxy=("localhost", proxy_port))
        assert forwarded["lookup_host"] == "localhost" and forwarded["business_ok"]
        assert forwarded["proxy_outcome"] == "forwarded"
        assert forwarded["request_target"] == f"http://service.invalid:{v4_port}/ok"
        assert proxy_events[-1] == (forwarded["request_target"], "forwarded")
        before_cache = len(origin_events)
        cached = trace_get("service.invalid", v4_port, "/cache", proxy=("localhost", proxy_port))
        assert cached["business_ok"] and cached["proxy_outcome"] == "cache-hit"
        assert proxy_events[-1] == (cached["request_target"], "cache-hit")
        assert len(origin_events) == before_cache

        stop(v4, v4_thread)
        v4 = None
        upstream_failed = trace_get("service.invalid", v4_port, proxy=("localhost", proxy_port))
        assert upstream_failed["tcp_ok"] and upstream_failed["http_status"] == 503
        assert upstream_failed["failed_stage"] is None and not upstream_failed["business_ok"]
        assert upstream_failed["proxy_outcome"] == "upstream-connect-failed"
        assert proxy_events[-1] == (upstream_failed["request_target"], "upstream-connect-failed")
    finally:
        stop(proxy, proxy_thread)
    proxy_refused = trace_get("service.invalid", v4_port, proxy=("localhost", proxy_port))
    assert proxy_refused["failed_stage"] == "endpoint_tcp_connect"
    assert proxy_refused["http_status"] is None
finally:
    if v4 is not None:
        stop(v4, v4_thread)

v6, v6_thread = start(IPv6Server, "::1", OriginHandler)
try:
    v6_port = v6.server_port
    reverse = trace_get("service.invalid", v6_port,
                        resolver=ordered(v6_port, socket.AF_INET))
    assert reverse["business_ok"] and [(x["family"], x["connected"]) for x in reverse["attempts"]] == [
        ("AF_INET", False), ("AF_INET6", True)]
finally:
    stop(v6, v6_thread)

print("PASS: real ::1/127.0.0.1 candidate fallback both ways; proxy forward/cache/upstream 503; "
      "proxy refusal, simulated empty lookup, and origin-vs-proxy event evidence")
