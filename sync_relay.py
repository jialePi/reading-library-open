#!/usr/bin/env python3
"""Zero-knowledge ciphertext-only sync relay for Reading Library progress.

Stores ONLY opaque end-to-end encrypted `.rlp.json` envelopes keyed by a
domain-separated channel ID and authenticated by a hashed bearer token.
Never sees account names, passwords, or plaintext study records, and refuses
to store data inside the repository directory.
"""

import argparse
import base64
import binascii
import hashlib
import hmac
import http.server
import json
import os
from pathlib import Path
import re
import tempfile
import threading
import urllib.parse

FORMAT_HEADER = "reading-library/progress/v2"
MAX_BLOB_BYTES = 2 * 1024 * 1024
MAX_PEERS = 16
DEFAULT_MAX_REVISIONS = 8
DEFAULT_ALLOW_ORIGINS = ("http://127.0.0.1:8765", "http://localhost:8765")
REPO_ROOT = Path(__file__).resolve().parent

CHANNEL_RE = re.compile(r"^[0-9a-f]{64}$")
TOKEN_RE = re.compile(r"^[0-9a-f]{64}$")
DEVICE_RE = re.compile(r"^[0-9a-f-]{36}$")
REVISION_RE = re.compile(r"^rl-([0-9a-f-]{36})-(\d{13})-[0-9a-f-]{36}\.rlp\.json$")
HOST_RE = re.compile(r"^[A-Za-z0-9.\[\]:-]+$")

PEERS_PATH_RE = re.compile(r"^/api/v1/channels/([^/]+)/peers$")
REVISION_PATH_RE = re.compile(r"^/api/v1/channels/([^/]+)/revisions/([^/]+)$")
ENVELOPE_KEYS = frozenset({"format", "salt", "iv", "data"})


class RelayError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status
        self.message = message


def check_data_dir(raw_dir: str | Path) -> Path:
    resolved = Path(raw_dir).expanduser().resolve()
    if resolved == REPO_ROOT or REPO_ROOT in resolved.parents:
        raise ValueError(
            f"出于安全考虑，同步数据目录不能位于仓库内：{resolved}"
        )
    return resolved


def _decode_b64_strict(value: str, label: str) -> bytes:
    if not value or any(ch.isspace() for ch in value):
        raise RelayError(400, f"密文信封字段 {label} 不是合法的 Base64。")
    try:
        return base64.b64decode(value.encode("ascii"), validate=True)
    except (UnicodeEncodeError, binascii.Error):
        raise RelayError(400, f"密文信封字段 {label} 不是合法的 Base64。")


def validate_envelope(raw_bytes: bytes) -> None:
    if not raw_bytes:
        raise RelayError(400, "请求体不能为空。")
    if len(raw_bytes) > MAX_BLOB_BYTES:
        raise RelayError(413, "同步文件超过 2 MiB 上限。")
    try:
        obj = json.loads(raw_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise RelayError(400, "同步文件必须是合法的 UTF-8 JSON 密文信封。")
    if not isinstance(obj, dict) or frozenset(obj.keys()) != ENVELOPE_KEYS:
        raise RelayError(400, "只接受 reading-library/progress/v2 密文信封，拒绝明文数据。")
    if obj["format"] != FORMAT_HEADER:
        raise RelayError(400, "密文信封格式版本不受支持。")
    if not all(isinstance(obj[k], str) for k in ENVELOPE_KEYS):
        raise RelayError(400, "密文信封字段必须都是字符串。")
    if len(_decode_b64_strict(obj["salt"], "salt")) != 16:
        raise RelayError(400, "密文信封 salt 长度必须为 16 字节。")
    if len(_decode_b64_strict(obj["iv"], "iv")) != 12:
        raise RelayError(400, "密文信封 iv 长度必须为 12 字节。")
    if len(_decode_b64_strict(obj["data"], "data")) < 16:
        raise RelayError(400, "密文信封 data 长度不足（缺少 AES-GCM 认证标签）。")


def _atomic_write(target: Path, data: bytes) -> None:
    fd, tmp_name = tempfile.mkstemp(dir=target.parent, prefix=".tmp-")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
        os.replace(tmp_name, target)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def _etag_matches(header_value: str, current_etag: str) -> bool:
    if not header_value or not current_etag:
        return False
    for raw_tag in header_value.split(","):
        tag = raw_tag.strip()
        if tag.startswith("W/"):
            tag = tag[2:].strip()
        if tag == "*" or tag.strip('"') == current_etag:
            return True
    return False


def _token_hash(token: str) -> str:
    if not TOKEN_RE.fullmatch(token):
        raise RelayError(403, "缺少或无效的 X-Sync-Token。")
    return hashlib.sha256(token.encode("ascii")).hexdigest()


class RelayStore:
    def __init__(self, data_dir: str | Path, max_revisions: int = DEFAULT_MAX_REVISIONS):
        if max_revisions < 1 or max_revisions > 64:
            raise ValueError("max_revisions 必须在 1 到 64 之间。")
        self.data_dir = check_data_dir(data_dir)
        self.max_revisions = max_revisions
        self._locks_guard = threading.Lock()
        self._locks: dict[str, threading.Lock] = {}

    def _channel_lock(self, channel_id: str) -> threading.Lock:
        with self._locks_guard:
            lock = self._locks.get(channel_id)
            if lock is None:
                lock = threading.Lock()
                self._locks[channel_id] = lock
            return lock

    def _channel_dir(self, channel_id: str) -> Path:
        if not CHANNEL_RE.fullmatch(channel_id):
            raise RelayError(400, "频道标识格式不正确。")
        return self.data_dir / channel_id

    def _load_meta(self, ch_dir: Path) -> dict | None:
        meta_path = ch_dir / "meta.json"
        if not meta_path.is_file():
            return None
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            raise RelayError(500, "频道元数据读取失败。")
        if not isinstance(meta, dict) or not isinstance(meta.get("auth_hash"), str) or not isinstance(meta.get("devices"), dict):
            raise RelayError(500, "频道元数据损坏。")
        return meta

    def _verify_auth(self, meta: dict, token_digest: str) -> None:
        if not hmac.compare_digest(meta["auth_hash"], token_digest):
            raise RelayError(403, "访问被拒绝，请核对档案名与口令。")

    def put_revision(
        self,
        channel_id: str,
        filename: str,
        token: str,
        raw_bytes: bytes,
        idempotency_key: str = "",
    ) -> tuple[int, dict]:
        ch_dir = self._channel_dir(channel_id)
        token_digest = _token_hash(token)
        match = REVISION_RE.fullmatch(filename)
        if not match:
            raise RelayError(400, "修订文件名格式不正确。")
        if idempotency_key and not TOKEN_RE.fullmatch(idempotency_key):
            raise RelayError(400, "X-Idempotency-Key 格式不正确。")
        validate_envelope(raw_bytes)
        device_id, rev_time = match.group(1), match.group(2)
        blob_sha256 = hashlib.sha256(raw_bytes).hexdigest()

        with self._channel_lock(channel_id):
            meta = self._load_meta(ch_dir)
            if meta is not None:
                self._verify_auth(meta, token_digest)
            else:
                meta = {"version": 1, "auth_hash": token_digest, "devices": {}}

            devices = meta["devices"]
            entry = devices.get(device_id)
            if entry is not None:
                history = entry.get("history", [])
                for row in history:
                    if row.get("file") == filename:
                        if row.get("blob_sha256") == blob_sha256:
                            return 200, {
                                "status": "duplicate",
                                "deduplicated": True,
                                "filename": filename,
                                "revision_count": len(history),
                            }
                        raise RelayError(409, "同一修订文件名已存在不同内容。")
                if idempotency_key and entry.get("latest_idempotency_key") == idempotency_key:
                    return 200, {
                        "status": "duplicate",
                        "deduplicated": True,
                        "filename": entry["latest_file"],
                        "revision_count": len(history),
                    }
            else:
                if len(devices) >= MAX_PEERS:
                    raise RelayError(409, "该频道设备数量已达上限（16）。")
                history = []
                entry = {
                    "latest_file": "",
                    "latest_time": "",
                    "latest_blob_sha256": "",
                    "latest_idempotency_key": "",
                    "history": history,
                }
                devices[device_id] = entry

            ch_dir.mkdir(parents=True, exist_ok=True)
            _atomic_write(ch_dir / filename, raw_bytes)

            record = {
                "file": filename,
                "time": rev_time,
                "blob_sha256": blob_sha256,
                "idempotency_key": idempotency_key,
            }
            history.append(record)
            if not entry["latest_file"] or rev_time >= entry["latest_time"]:
                entry["latest_file"] = filename
                entry["latest_time"] = rev_time
                entry["latest_blob_sha256"] = blob_sha256
                entry["latest_idempotency_key"] = idempotency_key

            pruned_files: list[str] = []
            if len(history) > self.max_revisions:
                # Preserve latest_file and drop the oldest timestamps first.
                ranked = sorted(
                    enumerate(history),
                    key=lambda item: (item[1]["file"] == entry["latest_file"], item[1]["time"], item[0]),
                )
                drop_count = len(history) - self.max_revisions
                drop_indices = {idx for idx, _ in ranked[:drop_count]}
                kept = []
                for idx, item in enumerate(history):
                    if idx in drop_indices:
                        pruned_files.append(item["file"])
                    else:
                        kept.append(item)
                entry["history"] = kept
                history = kept

            _atomic_write(
                ch_dir / "meta.json",
                json.dumps(meta, ensure_ascii=False, separators=(",", ":")).encode("utf-8"),
            )
            for old_name in pruned_files:
                if REVISION_RE.fullmatch(old_name):
                    (ch_dir / old_name).unlink(missing_ok=True)

            return 201, {
                "status": "created",
                "deduplicated": False,
                "filename": filename,
                "revision_count": len(history),
            }

    def get_peers(
        self,
        channel_id: str,
        token: str,
        exclude: str = "",
        if_none_match: str = "",
    ) -> tuple[int, dict | None, str]:
        ch_dir = self._channel_dir(channel_id)
        token_digest = _token_hash(token)
        if exclude and not DEVICE_RE.fullmatch(exclude):
            raise RelayError(400, "exclude 设备标识格式不正确。")

        with self._channel_lock(channel_id):
            meta = self._load_meta(ch_dir)
            if meta is None:
                return 200, {"exists": False, "etag": "", "peers": []}, ""
            self._verify_auth(meta, token_digest)

            selected = [
                (dev, info)
                for dev, info in sorted(meta["devices"].items())
                if dev != exclude and info.get("latest_file")
            ]
            digest_input = [
                [dev, info["latest_file"], info["latest_blob_sha256"]]
                for dev, info in selected
            ]
            etag = hashlib.sha256(
                json.dumps(digest_input, separators=(",", ":")).encode("utf-8")
            ).hexdigest()[:32]
            if _etag_matches(if_none_match, etag):
                return 304, None, etag

            peers = []
            for dev, info in selected:
                fname = info["latest_file"]
                if not REVISION_RE.fullmatch(fname):
                    raise RelayError(500, "频道修订文件名异常。")
                target = ch_dir / fname
                try:
                    payload = target.read_text(encoding="utf-8")
                except OSError:
                    raise RelayError(500, "同步密文读取失败。")
                peers.append({
                    "device": dev,
                    "filename": fname,
                    "sha256": info["latest_blob_sha256"],
                    "payload": payload,
                })
            return 200, {"exists": True, "etag": etag, "peers": peers}, etag


class SyncRelayServer(http.server.ThreadingHTTPServer):
    allow_reuse_address = True

    def __init__(
        self,
        server_address: tuple[str, int],
        store: RelayStore,
        allow_origins: tuple[str, ...] = DEFAULT_ALLOW_ORIGINS,
        allow_hosts: tuple[str, ...] = (),
    ):
        self.store = store
        self.bind_host = server_address[0]
        self.allow_origins = frozenset(allow_origins)
        self.explicit_hosts = frozenset(allow_hosts)
        super().__init__(server_address, _RelayHandler)
        port = self.server_port
        hosts = {f"127.0.0.1:{port}", f"localhost:{port}", *self.explicit_hosts}
        if self.bind_host not in ("127.0.0.1", "localhost", "0.0.0.0"):
            hosts.add(f"{self.bind_host}:{port}")
        self.allowed_hosts = frozenset(hosts)
        self.allow_any_valid_host = self.bind_host not in ("127.0.0.1", "localhost")


class _RelayHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def _check_origin_host(self) -> str | None:
        host = (self.headers.get("Host") or "").strip()
        if not host or not HOST_RE.fullmatch(host):
            return None
        if not self.server.allow_any_valid_host and host not in self.server.allowed_hosts:
            return None
        origin = (self.headers.get("Origin") or "").strip()
        if not origin or origin not in self.server.allow_origins:
            return None
        return origin

    def _add_cors_headers(self, origin: str, preflight: bool = False) -> None:
        self.send_header("Access-Control-Allow-Origin", origin)
        self.send_header("Vary", "Origin")
        self.send_header(
            "Access-Control-Allow-Headers",
            "Content-Type, X-Sync-Token, X-Idempotency-Key, If-None-Match",
        )
        self.send_header("Access-Control-Allow-Methods", "GET, PUT, OPTIONS")
        self.send_header("Access-Control-Expose-Headers", "ETag")
        if preflight:
            self.send_header("Access-Control-Max-Age", "300")

    def _send_json(
        self,
        code: int,
        obj: dict,
        origin: str | None = None,
        etag: str = "",
    ) -> None:
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        if etag:
            self.send_header("ETag", f'"{etag}"')
        if origin:
            self._add_cors_headers(origin)
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def _send_not_modified(self, origin: str, etag: str) -> None:
        self.send_response(304)
        self.send_header("Cache-Control", "no-store")
        if etag:
            self.send_header("ETag", f'"{etag}"')
        self._add_cors_headers(origin)
        self.end_headers()

    def do_OPTIONS(self):
        origin = self._check_origin_host()
        if not origin:
            return self._send_json(403, {"error": "Origin 或 Host 未获授权。"})
        self.send_response(204)
        self.send_header("Cache-Control", "no-store")
        self._add_cors_headers(origin, preflight=True)
        self.end_headers()

    def do_GET(self):
        origin = self._check_origin_host()
        if not origin:
            return self._send_json(403, {"error": "Origin 或 Host 未获授权。"})
        parsed = urllib.parse.urlsplit(self.path)
        if parsed.path == "/api/v1/health":
            return self._send_json(
                200,
                {
                    "ok": True,
                    "service": "reading-library-sync-relay",
                    "format": FORMAT_HEADER,
                    "maxBytes": MAX_BLOB_BYTES,
                    "maxPeers": MAX_PEERS,
                },
                origin,
            )
        match = PEERS_PATH_RE.fullmatch(parsed.path)
        if not match:
            return self._send_json(404, {"error": "未找到接口。"}, origin)
        query = urllib.parse.parse_qs(parsed.query, keep_blank_values=True)
        exclude = ""
        if "exclude" in query:
            exclude = query["exclude"][0]
            if not exclude:
                return self._send_json(400, {"error": "exclude 参数不能为空。"}, origin)
        token = (self.headers.get("X-Sync-Token") or "").strip()
        if_none_match = (self.headers.get("If-None-Match") or "").strip()
        try:
            code, payload, etag = self.server.store.get_peers(
                match.group(1), token, exclude=exclude, if_none_match=if_none_match
            )
        except RelayError as exc:
            return self._send_json(exc.status, {"error": exc.message}, origin)
        if code == 304:
            return self._send_not_modified(origin, etag)
        return self._send_json(code, payload, origin, etag=etag)

    def do_PUT(self):
        origin = self._check_origin_host()
        if not origin:
            return self._send_json(403, {"error": "Origin 或 Host 未获授权。"})
        parsed = urllib.parse.urlsplit(self.path)
        match = REVISION_PATH_RE.fullmatch(parsed.path)
        if not match:
            return self._send_json(404, {"error": "未找到接口。"}, origin)
        token = (self.headers.get("X-Sync-Token") or "").strip()
        idempotency_key = (self.headers.get("X-Idempotency-Key") or "").strip()
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return self._send_json(400, {"error": "无效的 Content-Length。"}, origin)
        if length <= 0:
            return self._send_json(400, {"error": "请求体不能为空。"}, origin)
        if length > MAX_BLOB_BYTES:
            return self._send_json(413, {"error": "同步文件超过 2 MiB 上限。"}, origin)
        raw_bytes = self.rfile.read(length)
        if len(raw_bytes) != length:
            return self._send_json(400, {"error": "请求体不完整。"}, origin)
        try:
            code, payload = self.server.store.put_revision(
                match.group(1),
                match.group(2),
                token,
                raw_bytes,
                idempotency_key=idempotency_key,
            )
        except RelayError as exc:
            return self._send_json(exc.status, {"error": exc.message}, origin)
        return self._send_json(code, payload, origin)


def _self_test() -> None:
    sample_env = json.dumps(
        {
            "format": FORMAT_HEADER,
            "salt": base64.b64encode(b"s" * 16).decode("ascii"),
            "iv": base64.b64encode(b"i" * 12).decode("ascii"),
            "data": base64.b64encode(b"c" * 32).decode("ascii"),
        }
    ).encode("utf-8")
    channel = "a" * 64
    token = "b" * 64
    idem = "c" * 64
    fname1 = "rl-11111111-1111-1111-1111-111111111111-1700000000001-22222222-2222-2222-2222-222222222222.rlp.json"
    fname2 = "rl-11111111-1111-1111-1111-111111111111-1700000000002-33333333-3333-3333-3333-333333333333.rlp.json"
    with tempfile.TemporaryDirectory(prefix="rl-relay-selftest-") as tmp:
        store = RelayStore(tmp)
        code, res = store.put_revision(channel, fname1, token, sample_env, idem)
        assert code == 201 and not res["deduplicated"], (code, res)
        code2, res2 = store.put_revision(channel, fname2, token, sample_env, idem)
        assert code2 == 200 and res2["deduplicated"] and res2["revision_count"] == 1, (code2, res2)
        pcode, peers, etag = store.get_peers(channel, token)
        assert pcode == 200 and len(peers["peers"]) == 1 and etag, (pcode, peers, etag)
        ncode, body, _ = store.get_peers(channel, token, if_none_match=f'"{etag}"')
        assert ncode == 304 and body is None, (ncode, body)
    print("PASS sync_relay self-test: envelope=ok, dedup=ok, etag-304=ok")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--serve", action="store_true", help="启动零知识加密同步中继服务")
    parser.add_argument("--bind", default="127.0.0.1", help="监听地址（默认 127.0.0.1）")
    parser.add_argument("--port", type=int, default=8767, help="监听端口（默认 8767）")
    parser.add_argument(
        "--data-dir",
        default=str(Path.home() / ".reading-library-sync"),
        help="密文存储目录（必须在仓库目录之外）",
    )
    parser.add_argument(
        "--allow-origin",
        action="append",
        default=[],
        help="允许的阅读器 Origin，可重复指定",
    )
    parser.add_argument(
        "--allow-host",
        action="append",
        default=[],
        help="允许的 Host 头，可重复指定",
    )
    parser.add_argument(
        "--max-revisions-per-device",
        type=int,
        default=DEFAULT_MAX_REVISIONS,
        help="每台设备最多保留的密文修订数（默认 8）",
    )
    parser.add_argument("--self-test", action="store_true", help="运行基础自检")
    args = parser.parse_args()
    if args.self_test:
        _self_test()
        return
    if not args.serve:
        parser.print_help()
        return
    try:
        store = RelayStore(args.data_dir, max_revisions=args.max_revisions_per_device)
    except ValueError as exc:
        parser.error(str(exc))
    origins = tuple(args.allow_origin) if args.allow_origin else DEFAULT_ALLOW_ORIGINS
    server = SyncRelayServer((args.bind, args.port), store, origins, tuple(args.allow_host))
    print(
        f"Reading Library sync relay listening at http://{args.bind}:{server.server_port}",
        flush=True,
    )
    print(f"Ciphertext data dir: {store.data_dir}", flush=True)
    print(f"Allowed origins: {', '.join(origins)}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
