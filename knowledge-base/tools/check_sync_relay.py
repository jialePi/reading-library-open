"""Unit and HTTP security checks for sync_relay.py (ciphertext-only relay)."""

import base64
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import threading
import urllib.error
import urllib.request
import uuid

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import sync_relay  # noqa: E402


def make_envelope(payload_seed: bytes) -> bytes:
    salt = hashlib.sha256(b"salt:" + payload_seed).digest()[:16]
    iv = hashlib.sha256(b"iv:" + payload_seed).digest()[:12]
    data = hashlib.sha256(b"data:" + payload_seed).digest() + payload_seed
    return json.dumps(
        {
            "format": sync_relay.FORMAT_HEADER,
            "salt": base64.b64encode(salt).decode("ascii"),
            "iv": base64.b64encode(iv).decode("ascii"),
            "data": base64.b64encode(data).decode("ascii"),
        },
        separators=(",", ":"),
    ).encode("utf-8")


def rev_name(device_id: str, ts_ms: int) -> str:
    return f"rl-{device_id}-{ts_ms:013d}-{uuid.uuid4()}.rlp.json"


def http_req(method: str, url: str, headers: dict | None = None, body: bytes | None = None):
    req = urllib.request.Request(url, data=body, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, resp.headers, resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.headers, exc.read()


def check_repo_guard() -> None:
    for bad in (ROOT, ROOT / "sync-test-dir", ROOT / "knowledge-base" / "sync"):
        try:
            sync_relay.check_data_dir(bad)
            raise AssertionError(f"should refuse repo path: {bad}")
        except ValueError:
            pass
    with tempfile.TemporaryDirectory(prefix="rl-guard-") as tmp:
        assert sync_relay.check_data_dir(tmp) == Path(tmp).resolve()


def check_http_and_security() -> None:
    allowed_origin = "http://127.0.0.1:8765"
    with tempfile.TemporaryDirectory(prefix="rl-relay-test-") as tmp:
        store = sync_relay.RelayStore(tmp, max_revisions=3)
        server = sync_relay.SyncRelayServer(
            ("127.0.0.1", 0),
            store,
            allow_origins=(allowed_origin,),
        )
        port = server.server_port
        base = f"http://127.0.0.1:{port}"
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            # 1. Origin and Host checks on health & OPTIONS.
            code, _, _ = http_req("GET", f"{base}/api/v1/health")
            assert code == 403, code
            code, _, _ = http_req(
                "GET", f"{base}/api/v1/health", headers={"Origin": "https://evil.example"}
            )
            assert code == 403, code
            code, _, _ = http_req(
                "GET",
                f"{base}/api/v1/health",
                headers={"Origin": allowed_origin, "Host": "evil.example"},
            )
            assert code == 403, code
            code, hdrs, raw = http_req(
                "OPTIONS", f"{base}/api/v1/health", headers={"Origin": allowed_origin}
            )
            assert code == 204 and hdrs.get("Access-Control-Allow-Origin") == allowed_origin, (
                code,
                dict(hdrs),
            )
            code, hdrs, raw = http_req(
                "GET", f"{base}/api/v1/health", headers={"Origin": allowed_origin}
            )
            assert code == 200 and hdrs.get("Access-Control-Allow-Origin") == allowed_origin
            health = json.loads(raw.decode("utf-8"))
            assert health["ok"] and health["format"] == sync_relay.FORMAT_HEADER

            ch_a = hashlib.sha256(b"channel-a").hexdigest()
            tok_a = hashlib.sha256(b"token-a").hexdigest()
            ch_b = hashlib.sha256(b"channel-b").hexdigest()
            tok_b = hashlib.sha256(b"token-b").hexdigest()
            ch_c = hashlib.sha256(b"channel-c").hexdigest()
            tok_c = hashlib.sha256(b"token-c").hexdigest()
            dev1 = str(uuid.uuid4())
            dev2 = str(uuid.uuid4())
            auth_a = {"Origin": allowed_origin, "X-Sync-Token": tok_a}
            auth_b = {"Origin": allowed_origin, "X-Sync-Token": tok_b}

            # 2. Non-existent channel GET does not create a directory on disk.
            code, _, raw = http_req(
                "GET",
                f"{base}/api/v1/channels/{ch_c}/peers",
                headers={"Origin": allowed_origin, "X-Sync-Token": tok_c},
            )
            assert code == 200
            assert json.loads(raw.decode("utf-8")) == {"exists": False, "etag": "", "peers": []}
            assert not (Path(tmp) / ch_c).exists()

            # 3. Validation failures: plaintext, oversized, invalid paths/tokens.
            f1 = rev_name(dev1, 1700000000001)
            code, _, _ = http_req(
                "PUT",
                f"{base}/api/v1/channels/{ch_a}/revisions/{f1}",
                headers={**auth_a, "Content-Type": "application/json"},
                body=b'{"plain":"secret-bookmark"}',
            )
            assert code == 400, code

            import http.client
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
            conn.putrequest("PUT", f"/api/v1/channels/{ch_a}/revisions/{f1}")
            for k, v in {**auth_a, "Content-Type": "application/json"}.items():
                conn.putheader(k, v)
            conn.putheader("Content-Length", str(sync_relay.MAX_BLOB_BYTES + 16))
            conn.endheaders()
            try:
                conn.send(b"{}")
            except OSError:
                pass
            resp = conn.getresponse()
            resp.read()
            code = resp.status
            conn.close()
            assert code == 413, code

            env1 = make_envelope(b"rev-1")
            code, _, _ = http_req(
                "PUT",
                f"{base}/api/v1/channels/not-a-channel/revisions/{f1}",
                headers=auth_a,
                body=env1,
            )
            assert code == 400, code
            code, _, _ = http_req(
                "PUT",
                f"{base}/api/v1/channels/{ch_a}/revisions/bad.json",
                headers=auth_a,
                body=env1,
            )
            assert code == 400, code
            code, _, _ = http_req(
                "PUT",
                f"{base}/api/v1/channels/{ch_a}/revisions/{f1}",
                headers={"Origin": allowed_origin, "X-Sync-Token": "short"},
                body=env1,
            )
            assert code == 403, code
            code, _, _ = http_req(
                "PUT",
                f"{base}/api/v1/channels/{ch_a}/revisions/{f1}",
                headers={**auth_a, "X-Idempotency-Key": "bad-key"},
                body=env1,
            )
            assert code == 400, code

            # 4. Valid PUT -> 201, zero raw token on disk.
            idem1 = hashlib.sha256(b"idem-1").hexdigest()
            code, _, raw = http_req(
                "PUT",
                f"{base}/api/v1/channels/{ch_a}/revisions/{f1}",
                headers={**auth_a, "Content-Type": "application/json", "X-Idempotency-Key": idem1},
                body=env1,
            )
            assert code == 201, (code, raw)
            body = json.loads(raw.decode("utf-8"))
            assert body["status"] == "created" and not body["deduplicated"] and body["revision_count"] == 1
            meta_raw = (Path(tmp) / ch_a / "meta.json").read_text(encoding="utf-8")
            assert tok_a not in meta_raw
            assert hashlib.sha256(tok_a.encode("ascii")).hexdigest() in meta_raw

            # 5. Two-layer retry deduplication & immutability.
            code, _, raw = http_req(
                "PUT",
                f"{base}/api/v1/channels/{ch_a}/revisions/{f1}",
                headers={**auth_a, "X-Idempotency-Key": idem1},
                body=env1,
            )
            assert code == 200 and json.loads(raw.decode("utf-8"))["deduplicated"]

            code, _, _ = http_req(
                "PUT",
                f"{base}/api/v1/channels/{ch_a}/revisions/{f1}",
                headers={**auth_a, "X-Idempotency-Key": idem1},
                body=make_envelope(b"tampered"),
            )
            assert code == 409, code

            f1_retry = rev_name(dev1, 1700000000002)
            code, _, raw = http_req(
                "PUT",
                f"{base}/api/v1/channels/{ch_a}/revisions/{f1_retry}",
                headers={**auth_a, "X-Idempotency-Key": idem1},
                body=env1,
            )
            body = json.loads(raw.decode("utf-8"))
            assert code == 200 and body["deduplicated"] and body["filename"] == f1
            assert body["revision_count"] == 1
            disk_revs = list((Path(tmp) / ch_a).glob("*.rlp.json"))
            assert len(disk_revs) == 1, disk_revs

            # New revisions and pruning past max_revisions=3.
            for idx in (3, 4, 5):
                fn = rev_name(dev1, 1700000000000 + idx)
                ik = hashlib.sha256(f"idem-{idx}".encode()).hexdigest()
                code, _, raw = http_req(
                    "PUT",
                    f"{base}/api/v1/channels/{ch_a}/revisions/{fn}",
                    headers={**auth_a, "X-Idempotency-Key": ik},
                    body=make_envelope(f"rev-{idx}".encode()),
                )
                assert code == 201, (code, raw)
            disk_revs = list((Path(tmp) / ch_a).glob("*.rlp.json"))
            assert len(disk_revs) == 3, disk_revs
            assert not (Path(tmp) / ch_a / f1).exists()

            # 6. Peers listing, exclude, ETag, and 304 Not Modified.
            code, hdrs, raw = http_req(
                "GET", f"{base}/api/v1/channels/{ch_a}/peers?exclude={dev1}", headers=auth_a
            )
            assert code == 200
            data = json.loads(raw.decode("utf-8"))
            assert data["exists"] and data["peers"] == []

            code, hdrs, raw = http_req(
                "GET", f"{base}/api/v1/channels/{ch_a}/peers?exclude={dev2}", headers=auth_a
            )
            assert code == 200
            etag = hdrs.get("ETag")
            data = json.loads(raw.decode("utf-8"))
            assert etag and len(data["peers"]) == 1 and data["peers"][0]["device"] == dev1

            code, _, raw304 = http_req(
                "GET",
                f"{base}/api/v1/channels/{ch_a}/peers?exclude={dev2}",
                headers={**auth_a, "If-None-Match": etag},
            )
            assert code == 304 and raw304 == b"", (code, raw304)

            code, _, raw_w = http_req(
                "GET",
                f"{base}/api/v1/channels/{ch_a}/peers?exclude={dev2}",
                headers={**auth_a, "If-None-Match": f"W/{etag}"},
            )
            assert code == 304 and raw_w == b"", code

            # 7. Account isolation (wrong token on ch_a; distinct ch_b).
            code, _, _ = http_req("GET", f"{base}/api/v1/channels/{ch_a}/peers", headers=auth_b)
            assert code == 403, code
            code, _, _ = http_req(
                "PUT",
                f"{base}/api/v1/channels/{ch_a}/revisions/{rev_name(dev2, 1700000000010)}",
                headers=auth_b,
                body=make_envelope(b"b-evil"),
            )
            assert code == 403, code
            code, _, raw = http_req(
                "PUT",
                f"{base}/api/v1/channels/{ch_b}/revisions/{rev_name(dev2, 1700000000011)}",
                headers=auth_b,
                body=make_envelope(b"b-own"),
            )
            assert code == 201, (code, raw)
            code, _, raw = http_req("GET", f"{base}/api/v1/channels/{ch_b}/peers", headers=auth_b)
            assert code == 200 and len(json.loads(raw.decode("utf-8"))["peers"]) == 1

            # 8. Max peers limit (16 devices total allowed, 17th rejected with 409).
            for i in range(2, sync_relay.MAX_PEERS + 1):
                dev_i = str(uuid.uuid4())
                code, _, _ = http_req(
                    "PUT",
                    f"{base}/api/v1/channels/{ch_a}/revisions/{rev_name(dev_i, 1700000000100 + i)}",
                    headers=auth_a,
                    body=make_envelope(f"peer-{i}".encode()),
                )
                assert code == 201, (i, code)
            extra_dev = str(uuid.uuid4())
            code, _, _ = http_req(
                "PUT",
                f"{base}/api/v1/channels/{ch_a}/revisions/{rev_name(extra_dev, 1700000000999)}",
                headers=auth_a,
                body=make_envelope(b"peer-17"),
            )
            assert code == 409, code
        finally:
            server.shutdown()
            server.server_close()


def check_browser_ui() -> None:
    import argparse  # noqa: F401
    from http.server import ThreadingHTTPServer
    import shutil
    from unittest.mock import patch
    from playwright.sync_api import expect, sync_playwright

    sys.path.insert(0, str(ROOT))
    import reader
    import reader_assets
    import study

    assets = reader_assets.load(ROOT / ".reader-cache")
    assert assets, "请先运行 python3 reader.py --prepare-offline"

    with tempfile.TemporaryDirectory(prefix="rl-sync-e2e-reader-") as r_tmp, \
            tempfile.TemporaryDirectory(prefix="rl-sync-e2e-relay-") as relay_tmp, \
            ThreadingHTTPServer(("127.0.0.1", 0), reader.Handler) as r_srv, \
            patch.object(reader.Handler, "vendor", assets), \
            patch.object(study, "LOG", Path(r_tmp) / "test.jsonl"):
        r_port = r_srv.server_port
        reader_url = f"http://localhost:{r_port}"
        store = sync_relay.RelayStore(relay_tmp, max_revisions=8)
        relay_srv = sync_relay.SyncRelayServer(
            ("127.0.0.1", 0),
            store,
            allow_origins=(reader_url,),
        )
        relay_url = f"http://127.0.0.1:{relay_srv.server_port}"
        r_thread = threading.Thread(target=r_srv.serve_forever, daemon=True)
        relay_thread = threading.Thread(target=relay_srv.serve_forever, daemon=True)
        r_thread.start()
        relay_thread.start()
        errors: list[str] = []
        relay_reqs: dict[str, list[str]] = {"a": [], "b": [], "c": []}
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
                try:
                    def open_progress(width: int, height: int, tag: str, init_js: str = ""):
                        ctx = browser.new_context(viewport={"width": width, "height": height})
                        if init_js:
                            ctx.add_init_script(init_js)
                        page = ctx.new_page()
                        page.set_default_timeout(15000)
                        page.on("pageerror", lambda err: errors.append(f"{tag}:pageerror:{err}"))
                        if tag in relay_reqs:
                            page.on(
                                "request",
                                lambda req, t=tag: relay_reqs[t].append(f"{req.method} {req.url}")
                                if req.url.startswith(relay_url) else None,
                            )
                        # Reproduce a mobile user opening the drawer before the course tree arrives.
                        pending_tree = []
                        if tag == "c":
                            page.route("**/api/tree", lambda route: pending_tree.append(route), times=1)
                        page.goto(reader_url)
                        page.wait_for_function("() => Boolean(history.state && (history.state.doc || history.state.tab))")
                        nav_btn = page.locator('button[data-nav="progress"]')
                        if not nav_btn.is_visible():
                            page.locator("#toggle-nav").click()
                        if tag == "c":
                            expect(nav_btn).to_be_visible()
                            tree_request, = pending_tree
                            tree_request.continue_()
                            expect(page.locator("#content .hero")).to_be_attached()
                            expect(page.locator("#toggle-nav")).to_have_attribute("aria-expanded", "true")
                        nav_btn.click()
                        expect(page.locator("#progress-title")).to_be_visible()
                        if tag == "c":
                            expect(nav_btn).to_be_hidden()
                        return ctx, page

                    def fill_creds(page, user="课堂样例", pwd="public-test-password-only"):
                        page.locator("#progress-name").fill(user)
                        page.locator("#progress-password").fill(pwd)

                    def enable_relay(page, user="课堂样例", pwd="public-test-password-only", drafts=True):
                        page.locator("#progress-auto-mode-relay").check()
                        page.locator("#progress-relay-url").fill(relay_url)
                        page.locator("#progress-code").set_checked(drafts)
                        fill_creds(page, user, pwd)
                        page.locator("#progress-auto-start").click()
                        expect(page.locator("#progress-auto-stop")).to_be_visible()
                        expect(page.locator("#progress-password")).to_have_value("")

                    # 1. Zero default requests & mobile layout at 375px.
                    ctx_a, page_a = open_progress(1280, 800, "a")
                    ctx_b, page_b = open_progress(375, 812, "b")
                    assert relay_reqs["a"] == [] and relay_reqs["b"] == []
                    assert page_a.evaluate("localStorage.length") == 0
                    assert page_b.evaluate("localStorage.length") == 0
                    assert page_b.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), (
                        page_b.evaluate("({sw: document.documentElement.scrollWidth, iw: window.innerWidth})")
                    )

                    # 2. Enable relay auto-sync on A & B; verify ciphertext-only disk & no leaked password/token.
                    bookmark = {"path": "课程地图.md", "title": "保密同步书签", "fragment": "编程第一步"}
                    drill_solo = {"version": 1, "items": {"M01.k2": {"state": "solo", "day": "2026-03-30"}}}
                    drill_retry = {"version": 1, "items": {"M01.k2": {"state": "retry", "day": "2026-03-30"}}}
                    draft_w1 = {"version": 1, "items": {"W1": {"code": "def secret_fn(): return 42", "input": "1,2"}}}
                    page_a.evaluate(
                        """([bm, dr, df]) => {
                            localStorage.setItem("reading-library/section/v1", JSON.stringify(bm));
                            localStorage.setItem("reading-library.drills.v1", JSON.stringify(dr));
                            localStorage.setItem("reading-library.lab.v1", JSON.stringify(df));
                        }""",
                        [bookmark, drill_solo, draft_w1],
                    )
                    enable_relay(page_a)
                    expect(page_a.locator("#progress-auto-status")).to_contain_text("已完成同步")
                    ls_dump_a = page_a.evaluate("JSON.stringify(Object.entries(localStorage))")
                    for secret in ("public-test-password-only", "X-Sync-Token", "authToken"):
                        assert secret not in ls_dump_a, f"secret leaked in localStorage: {secret}"
                    for path in Path(relay_tmp).rglob("*"):
                        if path.is_file():
                            text = path.read_text(encoding="utf-8")
                            for plain in ("课堂样例", "public-test-password-only", "保密同步书签", "secret_fn", "M01.k2"):
                                assert plain not in text, f"plaintext {plain!r} found in {path}"

                    enable_relay(page_b)
                    expect(page_b.locator("#progress-auto-status")).to_contain_text("已完成同步")
                    assert page_b.evaluate('JSON.parse(localStorage.getItem("reading-library/section/v1"))') == bookmark
                    assert page_b.evaluate('JSON.parse(localStorage.getItem("reading-library.lab.v1"))') == draft_w1
                    assert page_b.evaluate("document.documentElement.scrollWidth <= window.innerWidth")

                    def sync_and_wait(page):
                        prev = page.evaluate("window.learningProgress.getSyncStatus().stats.pulls")
                        page.locator("#progress-auto-sync-now").click()
                        page.wait_for_function(
                            "p => { const s = window.learningProgress.getSyncStatus(); return s.stats.pulls > p && s.state !== 'syncing'; }",
                            arg=prev,
                        )

                    # 3. Retry deduplication: 3 manual syncs with no change add 0 revision files.
                    def count_revs() -> int:
                        return len(list(Path(relay_tmp).rglob("*.rlp.json")))

                    rev_count_before = count_revs()
                    for _ in range(3):
                        sync_and_wait(page_a)
                        expect(page_a.locator("#progress-auto-status")).to_contain_text("去重")
                    assert count_revs() == rev_count_before, (rev_count_before, count_revs())

                    # 4. Offline edits on B + concurrent non-conflicting edit & sequential bookmark move on A -> auto catch-up.
                    moved_bookmark = {**bookmark, "title": "保密同步书签 · 新小节"}
                    ctx_b.set_offline(True)
                    page_b.evaluate("""() => {
                        localStorage.setItem("reading-library/retry/v1", JSON.stringify(["M03-1"]));
                        localStorage.setItem("reading-library.review.v1", JSON.stringify({
                            version: 1, items: {W1: {state: "solo", day: "2026-03-30", due: "2026-04-01", help: "", stage: 1}}
                        }));
                        window.dispatchEvent(new CustomEvent("progress-local-change", {detail: {key: "reading-library/retry/v1"}}));
                    }""")
                    page_a.evaluate("""([bm]) => {
                        const dr = JSON.parse(localStorage.getItem("reading-library.drills.v1"));
                        dr.items["M02.k1"] = {state: "solo", day: "2026-03-30"};
                        localStorage.setItem("reading-library.drills.v1", JSON.stringify(dr));
                        localStorage.setItem("reading-library/section/v1", JSON.stringify(bm));
                        window.dispatchEvent(new CustomEvent("progress-local-change", {detail: {key: "reading-library.drills.v1"}}));
                    }""", [moved_bookmark])
                    sync_and_wait(page_a)
                    expect(page_a.locator("#progress-auto-status")).to_contain_text("已完成同步")

                    ctx_b.set_offline(False)
                    sync_and_wait(page_b)
                    expect(page_b.locator("#progress-auto-status")).to_contain_text("已完成同步")
                    assert page_b.evaluate('JSON.parse(localStorage.getItem("reading-library/section/v1"))') == moved_bookmark
                    assert page_b.evaluate('JSON.parse(localStorage.getItem("reading-library.drills.v1")).items["M02.k1"].state') == "solo"
                    assert page_b.evaluate('JSON.parse(localStorage.getItem("reading-library/retry/v1"))') == ["M03-1"]
                    sync_and_wait(page_a)
                    expect(page_a.locator("#progress-auto-status")).to_contain_text("已完成同步")
                    assert page_a.evaluate('JSON.parse(localStorage.getItem("reading-library/retry/v1"))') == ["M03-1"]
                    assert page_a.evaluate('JSON.parse(localStorage.getItem("reading-library.review.v1")).items.W1.state') == "solo"

                    # 5. Same-day concurrent conflict pauses B, preserves both versions, and both A & B stay idle after resolution.
                    ctx_b.set_offline(True)
                    page_a.evaluate("""() => {
                        const dr = JSON.parse(localStorage.getItem("reading-library.drills.v1"));
                        dr.items["M01.k2"] = {state: "helped", day: "2026-03-30"};
                        localStorage.setItem("reading-library.drills.v1", JSON.stringify(dr));
                    }""")
                    sync_and_wait(page_a)
                    expect(page_a.locator("#progress-auto-status")).to_contain_text("已完成同步")
                    page_b.evaluate("""([dr]) => {
                        const cur = JSON.parse(localStorage.getItem("reading-library.drills.v1"));
                        cur.items["M01.k2"] = dr.items["M01.k2"];
                        localStorage.setItem("reading-library.drills.v1", JSON.stringify(cur));
                    }""", [drill_retry])
                    ctx_b.set_offline(False)
                    sync_and_wait(page_b)
                    expect(page_b.locator("#progress-auto-status")).to_contain_text("已暂停自动同步")
                    expect(page_b.locator('button[data-nav="progress"]')).to_have_attribute("data-sync-state", "paused_conflict")
                    expect(page_b.locator("#progress-auto-resolve")).to_be_visible()
                    assert page_b.evaluate('JSON.parse(localStorage.getItem("reading-library.drills.v1")).items["M01.k2"].state') == "retry"

                    page_b.locator("#progress-auto-resolve").click()
                    expect(page_b.locator("#progress-conflicts input[type=radio]")).to_have_count(2)
                    page_b.locator("#progress-conflicts label").filter(has_text="借助提示").locator("input").check()
                    page_b.locator("#progress-apply").click()
                    expect(page_b.locator("#progress-auto-status")).to_contain_text("恢复自动同步")
                    expect(page_b.locator('button[data-nav="progress"]')).to_have_attribute("data-sync-state", "idle")
                    assert page_b.evaluate('JSON.parse(localStorage.getItem("reading-library.drills.v1")).items["M01.k2"].state') == "helped"
                    # Both versions remain retained in vault & neither device re-pauses.
                    fill_creds(page_b)
                    page_b.locator("#progress-versions").click()
                    expect(page_b.locator("#progress-conflicts input[type=radio]")).to_have_count(2)
                    page_b.locator("#progress-cancel").click()
                    sync_and_wait(page_b)
                    expect(page_b.locator('button[data-nav="progress"]')).to_have_attribute("data-sync-state", "idle")
                    sync_and_wait(page_a)
                    expect(page_a.locator('button[data-nav="progress"]')).to_have_attribute("data-sync-state", "idle")

                    # 6. Second account isolation on same relay.
                    ctx_c, page_c = open_progress(390, 844, "c")
                    page_c.evaluate('localStorage.setItem("reading-library/retry/v1", JSON.stringify(["M09-2"]))')
                    enable_relay(page_c, user="另一位账号", pwd="another-safe-password-only")
                    expect(page_c.locator("#progress-auto-status")).to_contain_text("已完成同步")
                    assert len([p for p in Path(relay_tmp).iterdir() if p.is_dir()]) == 2
                    assert page_c.evaluate('localStorage.getItem("reading-library/section/v1")') is None
                    sync_and_wait(page_a)
                    assert "M09-2" not in page_a.evaluate('localStorage.getItem("reading-library/retry/v1")')

                    # 7. Stop sync stops future network calls.
                    page_a.locator("#progress-auto-stop").click()
                    expect(page_a.locator("#progress-auto-start")).to_be_visible()
                    reqs_after_stop = len(relay_reqs["a"])
                    page_a.evaluate("""() => {
                        const arr = JSON.parse(localStorage.getItem("reading-library/retry/v1"));
                        arr.push("M10-1");
                        localStorage.setItem("reading-library/retry/v1", JSON.stringify(arr));
                        window.dispatchEvent(new CustomEvent("progress-local-change", {detail: {key: "reading-library/retry/v1"}}));
                    }""")
                    page_a.wait_for_timeout(1500)
                    assert len(relay_reqs["a"]) == reqs_after_stop

                    # 8. Backup & restore after wiping localStorage.
                    page_a.locator("#progress-code").set_checked(True)
                    fill_creds(page_a)
                    with page_a.expect_download() as dl_info:
                        page_a.locator("#progress-export").click()
                    backup_bytes = dl_info.value.path().read_bytes()
                    page_a.evaluate("localStorage.clear()")
                    page_a.reload()
                    expect(page_a.locator("#progress-title")).to_be_visible()
                    assert page_a.evaluate("localStorage.length") == 0
                    page_a.locator("#progress-code").set_checked(True)
                    fill_creds(page_a)
                    page_a.locator("#progress-file").set_input_files({
                        "name": "backup.rlp.json", "mimeType": "application/json", "buffer": backup_bytes
                    })
                    expect(page_a.locator("#progress-apply")).to_be_visible()
                    page_a.locator("#progress-apply").click()
                    expect(page_a.locator("#progress-notice")).to_contain_text("已合入")
                    assert page_a.evaluate('JSON.parse(localStorage.getItem("reading-library/section/v1"))') == moved_bookmark
                    assert page_a.evaluate('JSON.parse(localStorage.getItem("reading-library.lab.v1"))') == draft_w1
                    assert "M10-1" in page_a.evaluate('JSON.parse(localStorage.getItem("reading-library/retry/v1"))')

                    # 9. Browser Sync Folder auto-sync mode with in-page directory stand-in.
                    mock_dir_js = """
                    const files = new Map();
                    window.__mockDir = files;
                    window.showDirectoryPicker = async () => ({
                      async *entries() { for (const [k, v] of files.entries()) yield [k, v]; },
                      async removeEntry(name) { files.delete(name); },
                      async getFileHandle(name, opts = {}) {
                        if (files.has(name)) return files.get(name);
                        if (!opts.create) throw new Error("missing");
                        const entry = {
                          kind: "file", data: "",
                          async isSameEntry(other) { return other === entry; },
                          async getFile() { return {size: entry.data.length, text: async () => entry.data}; },
                          async createWritable() {
                            let buf = "";
                            return {
                              async write(d) { buf = d; },
                              async close() { entry.data = buf; },
                              async abort() {},
                            };
                          },
                        };
                        files.set(name, entry);
                        return entry;
                      },
                    });
                    """
                    ctx_d, page_d = open_progress(1280, 800, "d", init_js=mock_dir_js)
                    page_d.evaluate('localStorage.setItem("reading-library/section/v1", JSON.stringify(' + json.dumps(bookmark) + '))')
                    page_d.locator("#progress-auto-mode-dir").check()
                    fill_creds(page_d)
                    page_d.locator("#progress-auto-start").click()
                    expect(page_d.locator("#progress-auto-status")).to_contain_text("已完成同步")
                    assert page_d.evaluate("window.__mockDir.size") == 1
                    sync_and_wait(page_d)
                    expect(page_d.locator("#progress-auto-status")).to_contain_text("去重")
                    assert page_d.evaluate("window.__mockDir.size") == 1
                    page_d.locator("#progress-auto-stop").click()
                    expect(page_d.locator("#progress-auto-start")).to_be_visible()

                    assert not errors, errors
                    ctx_a.close()
                    ctx_b.close()
                    ctx_c.close()
                    ctx_d.close()
                finally:
                    browser.close()
        finally:
            relay_srv.shutdown()
            relay_srv.server_close()
            r_srv.shutdown()
    print(
        "PASS sync_relay browser E2E: zero-default, 375px, ciphertext-only, dedup, "
        "offline-merge, conflict-pause/resolve, isolation, stop, restore, folder-auto"
    )


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", action="store_true", help="运行 Playwright 多设备自动同步浏览器测试")
    args = parser.parse_args()
    check_repo_guard()
    check_http_and_security()
    print(
        "PASS sync_relay HTTP & security: repo-guard, Origin/Host, envelope, "
        "dedup, pruning, ETag-304, isolation, max-peers"
    )
    if args.browser:
        check_browser_ui()


if __name__ == "__main__":
    main()
