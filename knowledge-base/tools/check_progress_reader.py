"""Two isolated Chromium contexts. No requests leave the in-memory test origin."""
import json
from pathlib import Path
import shutil


WEB = Path(__file__).resolve().parents[2] / "web"
DRILL = "reading-library.drills.v1"
MARK = "reading-library/section/v1"
VAULT = "reading-library.progress.v2"
DAY = "2026-03-30"


def check():
    from playwright.sync_api import expect, sync_playwright

    html = """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <style>""" + "\n".join((WEB / f"{name}.css").read_text(encoding="utf-8")
                          for name in ("reader", "academy", "progress", "theme")) + """</style>
    <main><div id="content"></div></main><script>""" + (WEB / "progress.js").read_text(
        encoding="utf-8") + """</script><script>learningProgress.open()</script></html>"""
    errors = []
    origin = "https://progress.invalid/"
    with sync_playwright() as manager:
        browser = manager.chromium.launch(executable_path=shutil.which("chromium"))

        def tab(context):
            page = context.new_page()
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on("request", lambda req: errors.append(req.url) if req.url != origin else None)
            page.route("**/*", lambda route: route.fulfill(body=html, content_type="text/html")
                       if route.request.url == origin else route.abort())
            page.goto(origin)
            page.set_default_timeout(5000)
            return page

        def client(width):
            page = tab(browser.new_context(viewport={"width": width, "height": 800}))
            assert page.evaluate("localStorage.length") == 0
            assert page.evaluate("document.querySelector('main').scrollWidth <= innerWidth")
            return page

        def credentials(page, name="课堂样例"):
            page.locator("#progress-name").fill(name)
            page.locator("#progress-password").fill("only-test-fixture")

        def record(page, key, data):
            page.evaluate("([k,v]) => localStorage.setItem(k,JSON.stringify(v))", [key, data])

        def read(page, key):
            return page.evaluate("k => JSON.parse(localStorage.getItem(k))", key)

        def ratings(state):
            return {"version": 1, "items": {"M01.k3": {"state": state, "day": DAY}}}

        def imported(page, blob):
            page.locator("#progress-file").set_input_files({
                "name": "example.json", "mimeType": "application/json", "buffer": blob})

        source = client(1150)
        bookmark = {"path": "课程地图.md", "fragment": "编程第一步", "title": "仅此处的书签"}
        record(source, MARK, bookmark)
        record(source, DRILL, ratings("helped"))
        credentials(source)
        with source.expect_download() as request:
            source.locator("#progress-export").click()
        blob = request.value.path().read_bytes()
        assert bookmark["title"].encode() not in blob and b"M01.k3" not in blob
        assert read(source, VAULT)
        expect(source.locator("#progress-password")).to_have_value("")

        other = client(320)
        credentials(other, "不同使用者")
        imported(other, blob)
        expect(other.locator("#progress-notice")).to_contain_text("无法解锁")
        assert other.evaluate("localStorage.length") == 0
        record(other, DRILL, ratings("solo"))
        credentials(other)
        imported(other, blob)
        expect(other.locator("#progress-notice")).to_contain_text("1 项有不同版本")
        assert read(other, MARK) is None
        assert other.evaluate("document.querySelector('main').scrollWidth <= innerWidth")
        other.locator("#progress-cancel").click()
        assert read(other, VAULT) is None
        credentials(other)
        imported(other, blob)
        other.evaluate("""() => addEventListener("progress-merged", event => {
            window.mergedKeys = event.detail.changed;
        }, {once:true})""")
        other.locator("#progress-apply").click()
        expect(other.locator("#progress-notice")).to_contain_text("已合入")
        assert set(other.evaluate("mergedKeys")) == {MARK, VAULT}
        assert read(other, DRILL) == ratings("solo")
        assert read(other, MARK) == bookmark
        other.reload()
        credentials(other)
        other.locator("#progress-versions").click()
        radio = other.locator("#progress-conflicts input[type=radio]")
        expect(radio).to_have_count(2)
        radio.nth(1).check()
        other.locator("#progress-apply").click()
        expect(other.locator("#progress-notice")).to_contain_text("已合入")
        assert read(other, DRILL) == ratings("helped")
        credentials(other)
        imported(other, json.dumps(ratings("retry")).encode())
        expect(radio).to_have_count(3)
        other.locator("#progress-apply").click()
        expect(other.locator("#progress-notice")).to_contain_text("已合入")
        other.on("dialog", lambda dialog: dialog.accept())
        credentials(other)
        with other.expect_navigation():
            other.locator("#progress-lock").click()
        assert read(other, DRILL) is None and read(other, MARK) is None
        credentials(other, "另一人")
        other.locator("#progress-unlock").click()
        expect(other.locator("#progress-notice")).to_contain_text("无法解锁")
        assert read(other, DRILL) is None
        credentials(other)
        with other.expect_navigation():
            other.locator("#progress-unlock").click()
        assert read(other, MARK) == bookmark and read(other, DRILL) == ratings("helped")

        # An older settings page must not erase versions just saved in another tab.
        stale = tab(other.context)
        stale.locator("summary").click()
        previous = read(stale, VAULT)
        credentials(other)
        imported(other, json.dumps({**bookmark, "title": "另一页的新书签"}).encode())
        other.locator("#progress-apply").click()
        expect(other.locator("#progress-notice")).to_contain_text("已合入")
        newest = read(other, VAULT)
        assert newest and newest != previous
        stale.on("dialog", lambda dialog: dialog.accept())
        stale.locator("#progress-reset").click()
        assert read(other, VAULT) == newest
        expect(stale.locator("#progress-notice")).to_contain_text("已变化")
        credentials(stale)
        stale.locator("#progress-versions").click()
        expect(stale.locator("#progress-conflicts")).to_contain_text("另一页的新书签")
        # Simulate a change during the blocking confirmation, before it returns.
        stale.evaluate("""([key,value]) => {
            const original = window.confirm;
            window.confirm = () => {
                window.confirm = original;
                localStorage.setItem(key, JSON.stringify(value));
                return true;
            };
        }""", [VAULT, previous])
        stale.locator("#progress-reset").click()
        assert read(other, VAULT) == previous
        expect(stale.locator("#progress-notice")).to_contain_text("已变化")
        expect(stale.locator("#progress-preview")).to_be_hidden()
        stale.locator("#progress-reset").click()
        expect(stale.locator("#progress-reset")).to_be_hidden()
        assert read(other, VAULT) is None
        assert read(other, MARK) == bookmark and read(other, DRILL) == ratings("helped")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    check()
    print("PASS 进度备份与恢复，双浏览器上下文、离线冲突选择、旧 JSON、窄屏与零外发")
