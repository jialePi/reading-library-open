"""A miniature cache on IPv4 loopback. The IPv6 timeout and clock are synthetic."""

from contextlib import contextmanager
import http.client
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import socket
import sys
from threading import Thread

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from local_proxy_dualstack_trace import trace_get  # noqa: E402
from frames import check_frames  # noqa: E402


LOOPBACK = "127.0.0.1"
TTL = 5


@contextmanager
def serve(handler):
    with HTTPServer((LOOPBACK, 0), handler) as server:
        thread = Thread(target=server.serve_forever, args=(0.05,), daemon=True)
        thread.start()
        try:
            yield server.server_port
        finally:
            server.shutdown()
            thread.join()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def reply(self, status, tag, body, outcome=None, age=0):
        self.send_response(status)
        self.send_header("ETag", tag)
        self.send_header("Cache-Control", f"max-age={TTL}")
        if outcome:
            self.send_header("X-Lab-Proxy-Outcome", outcome)
            self.send_header("Age", str(age))
        if status != 304:
            self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if body:
            self.wfile.write(body)


def check_proxy():
    # Requests are serialized. All three roles use the same teaching clock.
    events = []
    proxy_requests = []
    cached = {}

    class Origin(Handler):
        def do_GET(self):
            if self.path != "/notice":
                self.send_error(404)
                return
            tag, content = ('"a"', b"open") if now < 6 else ('"b"', b"closed")
            condition = self.headers.get("If-None-Match")
            status = 304 if condition == tag else 200
            events.append((now, condition, status))
            self.reply(status, tag, b"" if status == 304 else content)

    class Proxy(Handler):
        def do_GET(self):
            if self.path != f"http://service.invalid:{origin_port}/notice":
                self.send_error(400)
                return
            proxy_requests.append(now)
            if cached and now - cached["saved"] < TTL:
                outcome = "fresh"
            else:
                headers = {"If-None-Match": cached["tag"]} if cached else {}
                upstream = http.client.HTTPConnection(LOOPBACK, origin_port, timeout=3)
                try:
                    upstream.request("GET", "/notice", headers=headers)
                    response = upstream.getresponse()
                    data = response.read()
                    if response.status == 304:
                        assert cached and not data and response.getheader("ETag") == cached["tag"]
                        outcome = "validated"
                    elif response.status == 200:
                        outcome = "replace" if cached else "fill"
                        cached.update(tag=response.getheader("ETag"), data=data)
                    else:
                        self.send_error(502)
                        return
                    cached["saved"] = now
                finally:
                    upstream.close()
            self.reply(200, cached["tag"], cached["data"], outcome, now - cached["saved"])

    with serve(Origin) as origin_port, serve(Proxy) as proxy_port:
        def ipv4_only(*_):
            return [(socket.AF_INET, socket.SOCK_STREAM, 0, "", (LOOPBACK, proxy_port))]

        def request(candidates):
            for candidate in candidates:
                if candidate == "v6-timeout":
                    print(f"t={now} client->proxy IPv6 timeout at +40ms (simulated)")
                    continue
                assert candidate == "v4"
                return trace_get(
                    "service.invalid", origin_port, "/notice",
                    proxy=("proxy.invalid", proxy_port), resolver=ipv4_only,
                )
            return None

        cases = [
            (0, "fill", b"open"), (3, "fresh", b"open"), (5, "validated", b"open"),
            (7, "fresh", b"open"), (10, "replace", b"closed"),
        ]
        for now, outcome, body in cases:
            before = len(events)
            choices = ["v6-timeout", "v4"] if now == 5 else ["v4"]
            result = request(choices)
            assert result["tcp_ok"] and result["http_status"] == 200
            assert result["proxy_outcome"] == outcome and result["body"] == body
            print(f"t={now} client=IPv4/200/{body!r} proxy={outcome} origin={events[before:]}")
        # A final attempt with no fallback cannot reach either service.
        now = 11
        failed = request(["v6-timeout"])
        assert failed is None
    assert proxy_requests == [0, 3, 5, 7, 10]
    assert events == [(0, None, 200), (5, '"a"', 304), (10, '"a"', 200)]


if __name__ == "__main__":
    check_proxy()
    check_frames()
