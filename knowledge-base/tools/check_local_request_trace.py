"""Exercise each observable stage of the local request-tracing teaching probe."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import socket
import ssl
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
from local_request_trace import probe


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        status, body = {
            "/ok": (200, b"ready"),
            "/missing": (404, b"missing"),
            "/error": (503, b"unavailable"),
        }.get(self.path, (404, b"missing"))
        self.send_response(status)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_args):
        pass


def start_server(context=None):
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    if context is not None:
        server.socket = context.wrap_socket(server.socket, server_side=True)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread


def stop_server(server, thread):
    server.shutdown()
    server.server_close()
    thread.join(timeout=2)
    assert not thread.is_alive()


http_server, http_thread = start_server()
port = http_server.server_port
try:
    good = probe("localhost", port)
    assert good["lookup_ok"] and good["tcp_ok"]
    assert good["tls_ok"] is None and good["failed_stage"] is None
    assert good["http_status"] == 200 and good["body"] == b"ready"

    missing = probe("localhost", port, "/missing")
    assert missing["tcp_ok"] and missing["http_status"] == 404
    assert missing["failed_stage"] is None

    unavailable = probe("localhost", port, "/error")
    assert unavailable["tcp_ok"] and unavailable["http_status"] == 503

    def simulated_lookup_failure(*_args):
        raise socket.gaierror("controlled lookup failure")

    failed_lookup = probe("localhost", port, resolver=simulated_lookup_failure)
    assert failed_lookup["failed_stage"] == "name_lookup"
    assert not failed_lookup["tcp_ok"]
finally:
    stop_server(http_server, http_thread)

refused = probe("localhost", port)
assert refused["lookup_ok"] and refused["failed_stage"] == "tcp_connect"
assert refused["http_status"] is None

with TemporaryDirectory() as temporary:
    certificate = str(Path(temporary) / "cert.pem")
    key = str(Path(temporary) / "key.pem")
    subprocess.run(
        [
            "openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
            "-days", "1", "-subj", "/CN=localhost",
            "-addext", "subjectAltName=DNS:localhost",
            "-keyout", key, "-out", certificate,
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(certificate, key)
    https_server, https_thread = start_server(context)
    try:
        tls_port = https_server.server_port
        untrusted = probe("localhost", tls_port, https=True)
        assert untrusted["lookup_ok"] and untrusted["tcp_ok"]
        assert untrusted["failed_stage"] == "tls_handshake"
        assert untrusted["http_status"] is None

        trusted = probe("localhost", tls_port, https=True, trust_file=certificate)
        assert trusted["tls_ok"] and trusted["http_status"] == 200
        assert trusted["body"] == b"ready"
    finally:
        stop_server(https_server, https_thread)

print("loopback request trace passed: lookup, TCP, TLS verification, HTTP 200/404/503")
print("lookup failure was simulated; no external DNS, public HTTPS, proxy or packet capture was tested")
