"""Exercise the exported subpath in separate browser profiles without a Python API."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import shutil
import tempfile
from threading import Thread
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

import build_app

BRAND = "LearnAtlas · 知途"
TAGLINE = "Map your knowledge. Master your craft."
BOOKMARK = "reading-library/section/v1"
EXAMPLE = {"path": "课程地图.md", "fragment": "编程第一步", "title": "示例书签-两台设备"}


class StaticFiles(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def open_menu(page, selector):
    if page.locator("#toggle-nav").get_attribute("aria-expanded") == "false":
        page.locator("#toggle-nav").click()
    page.locator(selector).click()


def credentials(page):
    page.locator("#progress-name").fill("测试档案")
    page.locator("#progress-password").fill("synthetic-backup-33")


def verify(browser, base, release):
    errors, requests = [], []

    def device(width):
        context = browser.new_context(viewport={"width": width, "height": 844}, has_touch=width < 800)
        context.on("request", lambda req: requests.append((req.method, req.url)))
        page = context.new_page()
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.set_default_timeout(30000)
        page.goto(base, wait_until="domcontentloaded")
        expect(page.locator(".home-lab")).to_be_visible(timeout=45000)
        expect(page).to_have_title(f"学习首页 · {BRAND}")
        expect(page.locator("#rail .identity")).to_have_text(BRAND)
        expect(page.locator('meta[name="apple-mobile-web-app-title"]')).to_have_attribute("content", "LearnAtlas")
        expect(page.locator("#offline-status + p")).to_contain_text(release[:12], timeout=90000)
        assert page.evaluate("navigator.serviceWorker.controller.scriptURL") == base + "sw.js"
        assert page.evaluate("document.body.scrollWidth <= innerWidth + 1")
        return page

    desktop = device(1360)
    # Check the parsed app identity. A relative "./" id resolves to the origin
    # root even when the manifest and the start URL are in a project directory.
    devtools = desktop.context.new_cdp_session(desktop)
    try:
        assert devtools.send("Page.getAppId")["appId"] == base, "Unexpected application identity"
    finally:
        devtools.detach()
    open_menu(desktop, "#offline-info")
    expect(desktop.locator("#offline-panel")).to_contain_text(BRAND)
    expect(desktop.locator("#offline-panel")).to_contain_text(TAGLINE)
    expect(desktop.locator("#app-install")).to_have_text("安装 LearnAtlas")
    expect(desktop.locator("#offline-status + p")).to_contain_text(release[:12])
    desktop.locator("#app-check").click()
    expect(desktop.locator("#offline-status")).to_contain_text("版本一致", timeout=30000)
    desktop.locator("#offline-panel button").first.click()
    desktop.evaluate("([key, entry]) => localStorage.setItem(key, JSON.stringify(entry))", [BOOKMARK, EXAMPLE])
    open_menu(desktop, '[data-nav="progress"]')
    expect(desktop).to_have_title(f"进度与备份 · {BRAND}")
    credentials(desktop)
    with desktop.expect_download() as download:
        desktop.locator("#progress-export").click()
    blob = download.value.path().read_bytes()
    assert EXAMPLE["title"].encode() not in blob
    assert desktop.locator("#progress-auto-start").is_hidden()

    phone = device(390)
    assert phone.evaluate("key => localStorage.getItem(key)", BOOKMARK) is None
    phone.locator(".home-lab").click()
    phone.locator("#lab-code").fill("""def summarize(raw):
    values = []
    for field in raw.split(","):
        s = field.strip()
        if not (1 <= len(s) <= 9 and s.isascii() and s.isdecimal()):
            raise ValueError()
        values.append(int(s))
    return len(values), sum(values), max(values)""")
    phone.locator("#lab-test").click()
    expect(phone.locator("#lab-result")).to_have_attribute("data-ok", "true", timeout=15000)
    phone.context.set_offline(True)
    assert phone.reload(wait_until="domcontentloaded").from_service_worker
    open_menu(phone, '[data-nav="home"]')
    phone.get_by_role("button", name="研读书目索引").click()
    expect(phone.locator("#prose h1")).to_contain_text("从书名找到证据")
    phone.get_by_role("link", name="R14", exact=True).click()
    expect(phone.locator(".doc-nav select")).to_have_value("来源与范围")
    phone.get_by_role("link", name="对照下卷第10章", exact=True).click()
    expect(phone.locator(".doc-nav select")).to_have_value("下卷第10章")
    phone.get_by_role("link", name="回到下卷第10章", exact=True).click()
    expect(phone.locator(".comparison")).to_be_visible()
    phone.locator(".cmp-timeline button").first.press("End")
    expect(phone.locator(".cmp-track")).to_have_count(2)
    expect(phone.locator(".cmp-figure")).to_contain_text("收到报告")
    assert phone.evaluate("document.body.scrollWidth <= innerWidth + 1")
    open_menu(phone, '[data-nav="home"]')
    phone.get_by_role("button", name="逐章研读").click()
    phone.locator('#prose a[href*="AG10.md"]').first.click()
    panel = phone.locator(".comparison")
    panel.locator(".cmp-timeline button").first.press("End")
    expect(panel.locator(".cmp-figure")).to_contain_text("相差 80 毫秒")
    assert phone.evaluate("document.body.scrollWidth <= innerWidth + 1")
    panel.get_by_role("button", name="重置").click()
    expect(panel.locator(".cmp-step")).to_have_text("1 / 3")
    phone.get_by_role("link", name="核对参考解").click()
    expect(phone.locator("#prose")).to_contain_text("关键路径")
    phone.get_by_role("link", name="返回独立练习").click()
    expect(phone.locator(".doc-nav select")).to_have_value("独立练习")
    open_menu(phone, '[data-nav="home"]')
    phone.get_by_role("button", name="研读书目索引").click()
    phone.get_by_role("link", name="《方法谈》六讲").click()
    phone.get_by_role("link", name="跨讲题参考解").click()
    expect(phone.locator(".doc-nav select")).to_have_value("跨讲题")
    phone.get_by_role("link", name="回到六讲目录").click()
    expect(phone.locator(".doc-nav select")).to_have_value("读完后再试一次")
    phone.get_by_role("link", name="只有一次机会，该测哪一组").click()
    phone.locator(".cmp-timeline button").first.press("End")
    expect(phone.locator(".comparison")).to_contain_text("17 到 19 分钟")
    assert phone.evaluate("document.body.scrollWidth <= innerWidth + 1")
    phone.get_by_role("link", name="核对参考解").click()
    expect(phone.locator("#prose")).to_contain_text("两个区间在 18 相遇")
    phone.get_by_role("link", name="返回独立练习").click()
    expect(phone.locator(".doc-nav select")).to_have_value("独立练习")
    phone.locator("button.find").click()
    phone.locator("#q").fill("为什么不用回头")
    phone.locator("#q").press("Enter")
    phone.get_by_role("button", name="打开 为什么不用回头", exact=True).first.click()
    expect(phone.locator(".doc-nav select")).to_have_value("为什么不用回头")
    expect(phone).to_have_title(re.compile(r" · " + re.escape(BRAND) + r"$"))
    open_menu(phone, '[data-nav="progress"]')
    credentials(phone)
    phone.locator("#progress-file").set_input_files(
        {"name": "transfer.json", "mimeType": "application/json", "buffer": blob})
    expect(phone.locator("#progress-apply")).to_be_visible(timeout=15000)
    assert phone.evaluate("key => localStorage.getItem(key)", BOOKMARK) is None
    phone.locator("#progress-apply").click()
    expect(phone.locator("#progress-notice")).to_contain_text("已合入")
    assert phone.evaluate("key => JSON.parse(localStorage.getItem(key))", BOOKMARK) == EXAMPLE
    phone.evaluate("key => localStorage.removeItem(key)", BOOKMARK)
    assert desktop.evaluate("key => JSON.parse(localStorage.getItem(key))", BOOKMARK) == EXAMPLE
    for page in (desktop, phone):
        assert page.evaluate("""async () => {
          const cache = await caches.open((await caches.keys()).find(k => k.startsWith("reading-library-app:")));
          const keys = await cache.keys();
          return keys.length > 50 && keys.every(k => !k.url.includes("?") && !k.url.endsWith("/release.json"));
        }""")
        page.context.close()
    assert requests and all(method == "GET" and url.startswith(base) and not urlsplit(url).query
                            and "/api/" not in url for method, url in requests), "unexpected request"
    assert not errors, errors
    print("PASS published reader: subpath, desktop, touch, offline search, separate records and encrypted transfer")


def check_resume(browser, base, release):
    """A bad file must not activate a partial course or discard verified files."""
    page = browser.new_page()
    downloads = []
    page.on("request", lambda req: downloads.append(req.url))
    sample = base + "data/samples.json"
    page.route(sample, lambda route: route.fulfill(status=200, body="{}"))
    page.goto(base, wait_until="domcontentloaded")
    expect(page.locator("#offline-info")).to_have_attribute("data-state", "error", timeout=45000)
    assert not page.evaluate("navigator.serviceWorker.controller !== null")
    cached = page.evaluate("""async () => {
      const key = (await caches.keys()).find(k => k.startsWith("reading-library-app:"));
      return (await (await caches.open(key)).keys()).map(r => r.url);
    }""")
    assert cached and sample not in cached and base + "release.json" not in cached
    page.evaluate("key => localStorage.setItem(key, 'keep')", BOOKMARK)
    page.unroute(sample)
    downloads.clear()
    open_menu(page, "#offline-info")
    page.locator("#app-check").click()
    expect(page.locator("#offline-status + p")).to_contain_text(release[:12], timeout=60000)
    assert sample in downloads and not set(cached).intersection(downloads)
    assert page.evaluate("key => localStorage.getItem(key)", BOOKMARK) == "keep"
    page.context.set_offline(True)
    assert page.reload(wait_until="domcontentloaded").from_service_worker
    page.context.close()
    print("PASS rejected corrupt asset, resumed without redownloading verified files")


def check_upgrade(browser, base, app, release):
    """Change only the disposable test artifact after the tablet installed it."""
    page = browser.new_page(viewport={"width": 820, "height": 1024}, has_touch=True)
    page.goto(base)
    expect(page.locator("#offline-status + p")).to_contain_text(release[:12], timeout=60000)
    page.evaluate("([key, entry]) => localStorage.setItem(key, JSON.stringify(entry))", [BOOKMARK, EXAMPLE])
    for name in ("release.json", "sw.js"):
        target = app / name
        target.write_bytes(target.read_bytes().replace(release.encode(), b"synthetic-release"))
    open_menu(page, "#offline-info")
    page.locator("#app-check").click()
    apply = page.get_by_role("button", name="立即更新")
    expect(apply).to_be_visible(timeout=60000)
    page.once("dialog", lambda dialog: dialog.dismiss())
    apply.click()
    expect(page.locator("#offline-status + p")).to_contain_text(release[:12])
    page.once("dialog", lambda dialog: dialog.accept())
    with page.expect_navigation(wait_until="domcontentloaded"):
        apply.click()
    expect(page.locator("#offline-status + p")).to_contain_text("synthetic-")
    assert page.evaluate("key => JSON.parse(localStorage.getItem(key))", BOOKMARK) == EXAMPLE
    page.context.close()
    print("PASS tablet upgrade: cancel, confirm and keep the saved bookmark")


def main():
    with tempfile.TemporaryDirectory() as folder:
        app = Path(folder) / "reading-library-open"
        release = build_app.build(app)
        manifest = json.loads((app / "app.webmanifest").read_bytes())
        assert manifest["name"] == BRAND and manifest["short_name"] == "LearnAtlas"
        assert TAGLINE in manifest["description"]
        assert manifest["start_url"] == manifest["scope"] == "./"
        assert manifest["id"] == f"/{app.name}/"
        assert all((app / icon["src"]).is_file() for icon in manifest["icons"])
        tree = json.loads((app / "data/tree.json").read_bytes())
        assert not tree["book_search"]
        docs = json.loads((app / "data/library.json").read_bytes())["docs"]
        for i in range(1, 7):
            for section in ("知识体系补全", "answers"):
                assert f"{section}/方法谈/DM{i:02}.md" in docs
        topics = {row["path"] for group in tree["domains"].values() for row in group}
        assert topics and topics <= docs.keys(), "Offline topic links must resolve to packaged documents"
        assert not any(path.suffix in (".sqlite", ".py", ".jsonl", ".tgz") for path in app.rglob("*"))
        handler = partial(StaticFiles, directory=folder)
        with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server, sync_playwright() as driver:
            Thread(target=server.serve_forever, daemon=True).start()
            try:
                browser = driver.chromium.launch(executable_path=shutil.which("chromium"))
                base = f"http://localhost:{server.server_port}/{app.name}/"
                verify(browser, base, release)
                check_resume(browser, base, release)
                check_upgrade(browser, base, app, release)
                browser.close()
            finally:
                server.shutdown()


if __name__ == "__main__":
    main()
