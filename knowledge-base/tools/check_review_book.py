"""Regression tests for the review notebook with a fake clock and isolated records."""
from datetime import date, datetime, timezone
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from unittest.mock import patch

from project_checks import KB, need

sys.path.insert(0, str(KB.parent))
import quiz_bank
import reader
import reader_assets
import study

STORE = "reading-library.review.v1"
DRILLS = "reading-library.drills.v1"


class Calendar(date):
    current = "2024-02-28"

    @classmethod
    def today(cls):
        return cls.fromisoformat(cls.current)


def check(page, base, expect):
    def time(day):
        Calendar.current = day
        page.clock.set_fixed_time(datetime.fromisoformat(day).replace(hour=12, tzinfo=timezone.utc))

    def rows(key):
        return page.locator(f'.review-row[data-task="{key}"]')

    def record(key):
        return page.evaluate("key => JSON.parse(localStorage.getItem(key)).items", STORE)[key]

    def show():
        page.evaluate("() => switchTab('review')")
        page.locator(".review-tabs").wait_for()

    def attempt(ok, mode="test", reason=None):
        page.evaluate("""([passed, mode, reason]) => dispatchEvent(new CustomEvent("lab-attempt",
          {detail:{task:"first_peak", passed, mode, reason, code:"private-code", input:"private-input"}}))""",
                      [ok, mode, reason])

    time("2024-02-28")
    page.goto(base)
    page.locator("#prose h1").wait_for()
    page.locator("#toggle-nav").click()
    page.get_by_role("button", name="错题与复习", exact=True).click()
    page.locator(".review-empty").wait_for()
    check_defer(page, expect, time)
    attempt(False)
    expect(rows("W1.peak")).to_contain_text("需要重做")
    expect(rows("W1.peak")).to_contain_text("2024-02-28")
    need(page.evaluate("key => localStorage.getItem(key)", STORE) is None, "默认不应持久化")
    page.locator(".review-storage input").check()
    need("private" not in page.evaluate("key => localStorage.getItem(key)", STORE), "不应保存代码或输入")

    rows("W1.peak").get_by_text("重做这题", exact=True).click()
    expect(page.locator('.lab-tabs [data-method="first_peak"]')).to_have_attribute("aria-pressed", "true")
    page.locator("#lab-test").click()
    page.locator("#lab-coach").get_by_text("给我一条提示", exact=True).click()
    show()
    attempt(True)
    need(record("W1.peak") == dict(state="helped", day="2024-02-28", due="2024-02-29",
                                  help="2024-02-28", stage=0), "求助当天不能算独立答对")
    time("2024-02-29")
    attempt(True, "run")
    need(record("W1.peak")["stage"] == 0, "单条运行不能算自测通过")
    attempt(True)
    attempt(True)
    need(record("W1.peak")["stage"] == 1 and record("W1.peak")["due"] == "2024-03-01",
         "同日重做不推进复测")
    time("2024-03-01")
    attempt(True)
    need(record("W1.peak")["due"] == "2024-03-07", "第 7 天")
    time("2024-03-07")
    attempt(True)
    need(record("W1.peak")["due"] == "2024-03-30", "第 30 天")
    time("2024-03-31")
    before = record("W1.peak")
    for reason in ("timeout", "output", "limit"):
        attempt(False, "run", reason)
        need(record("W1.peak") == before, "自选输入触发资源上限时应保留复测计划")
    attempt(False, "test", "timeout")
    need(record("W1.peak")["state"] == "missed" and record("W1.peak")["stage"] == 0,
         "延迟复测失败后要重新开始")
    expect(rows("W1.peak")).to_contain_text("最近求助　2024-02-28")

    # Legacy retry and drill data may be the only history after a JSON restore.
    page.evaluate("""() => {
      localStorage.setItem("reading-library/retry/v1", JSON.stringify(["M09-2", "M09-2"]));
      localStorage.setItem("reading-library.drills.v1", JSON.stringify({version:1,
        items:{"M05.k1":{state:"retry",day:"2024-02-27"}}}));
    }""")
    page.reload()
    page.locator(".review-tabs").wait_for()
    for key in ("M09-2", "M05.k1", "W1.peak"):
        expect(rows(key)).to_have_count(1)
    rows("M09-2").get_by_text("重做这题", exact=True).click()
    q = quiz_bank.read_bank(study.curriculum())["M09"][1]
    expect(page.locator(".quiz-prompt")).to_have_text(q["prompt"])
    page.locator(".quiz-choices span").get_by_text(q["options"][(q["answer"] + 1) % 3], exact=True).click()
    show()
    expect(rows("M09-2")).to_have_count(1)
    rows("M09-2").get_by_text("回看讲义", exact=True).click()
    expect(page.locator(".doc-path")).to_have_text(q["target"].split("#")[0])
    need(record("M09-2")["stage"] == 0, "复习讲义不能算答对")
    show()
    rows("M09-2").get_by_text("重做这题", exact=True).click()
    page.locator(".quiz-choices span").get_by_text(q["options"][q["answer"]], exact=True).click()
    need(record("M09-2")["due"] == "2024-04-01", "重做答对后安排次日")
    show()
    rows("M05.k1").get_by_text("重做这题", exact=True).click()
    page.locator(".drill-check").first.wait_for()
    page.locator("#prose summary", has_text="先想一步").first.click()
    page.locator("#prose a", has_text="核对第 1 组").first.click()
    expect(page.locator(".doc-path")).to_have_text("answers/drills/M05.md")
    need(record("M05.k1")["stage"] == 0 and record("M05.k1")["help"] == "2024-03-31",
         "查看答案及提示不能算掌握")
    show()
    toggle = page.locator(".review-storage input")
    toggle.uncheck()
    need(page.evaluate("key => localStorage.getItem(key)", STORE) is None, "移除本机记录")
    page.reload()
    expect(rows("M05.k1")).to_have_count(1)
    expect(rows("W1.peak")).to_have_count(0)
    for width in (320, 390, 1280):
        page.set_viewport_size({"width": width, "height": 760})
        need(page.evaluate("document.querySelector('main').scrollWidth <= document.querySelector('main').clientWidth + 1"),
             f"错题本过宽 {width}")


def check_tabs(browser, base, expect):
    context = browser.new_context(timezone_id="UTC", service_workers="block")
    context.set_default_timeout(6000)
    context.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base)
                  else route.abort())
    errors = []
    local, shared = context.new_page(), context.new_page()
    notebook = ".review-storage input"
    ratings = ".drill-board input[type=checkbox]"

    def open_review(page):
        page.evaluate("() => switchTab('review')")
        page.locator(notebook).wait_for()

    def rate(page, index):
        page.evaluate("() => drills.open('M05')")
        group = page.locator(".drill-mark").nth(index)
        group.get_by_text("需要重做", exact=True).click()
        group.get_by_text("回练清单与保存", exact=True).click()
        page.locator(ratings).wait_for()

    def saved(key):
        return shared.evaluate("k => JSON.parse(localStorage.getItem(k)).items", key)

    for index, page in enumerate([local, shared]):
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(base)
        page.locator("#prose h1").wait_for()
        page.evaluate("""id => {
            window.changes = [];
            addEventListener('storage', event => changes.push(event.key));
            reviewBook.mark(id, 'retry');
        }""", ["W1", "W1.peak"][index])
        rate(page, index)
    shared.locator(ratings).check()
    open_review(shared)
    shared.locator(notebook).check()
    local.wait_for_function("keys => keys.every(key => changes.includes(key))", arg=[STORE, DRILLS])
    local.evaluate("""keys => dispatchEvent(new CustomEvent("progress-merged",
                    {detail: {changed: keys}}))""", [STORE, DRILLS])
    expect(local.locator(ratings)).not_to_be_checked()
    need(list(local.evaluate("drills.reviewRecords()")) == ["M05.k1"], "他页开启保存覆盖了临时自评")
    rate(local, 2)
    upload = local.locator(".drill-board input[type=file]")
    upload.set_input_files({"name": "ratings.json", "mimeType": "application/json",
                            "buffer": json.dumps({"version": 1, "items": {
                                "M05.k4": {"day": "2024-01-01", "state": "retry"}}}).encode()})
    expect(local.locator(".drill-board")).to_contain_text("已合入 1 项")
    need(list(saved(DRILLS)) == ["M05.k2"], "临时页的自评或导入写进了本机")
    open_review(local)
    expect(local.locator(notebook)).not_to_be_checked()
    expect(local.locator('[data-task="W1"]')).to_have_count(1)
    expect(local.locator('[data-task="W1.peak"]')).to_have_count(0)
    need(set(saved(STORE)) == {"M05.k2", "W1.peak"}, "临时页的练习写进了本机")

    # Explicit opt-in adds missing records, preserving the other page's work.
    local.locator(notebook).check()
    expect(shared.locator('[data-task="W1"]')).to_have_count(1)
    need(set(saved(STORE)) == {"W1", "W1.peak", "M05.k1", "M05.k2", "M05.k3"}, "错题本漏项")
    local.evaluate("() => drills.open()")
    local.locator(ratings).check()
    need(set(saved(DRILLS)) == {f"M05.k{i}" for i in range(1, 5)}, "精练漏项")
    shared.locator(notebook).uncheck()
    open_review(local)
    expect(local.locator(notebook)).not_to_be_checked()
    local.evaluate("() => reviewBook.mark('W1', 'retry')")
    need(shared.evaluate("k => localStorage.getItem(k)", STORE) is None, "跨页取消后恢复了保存")
    shared.evaluate("() => localStorage.clear()")
    local.wait_for_function("changes.includes(null)")
    expect(local.locator('[data-task="W1"]')).to_have_count(1)

    # Simulate a newer write before this tab receives its storage event.
    keep = local.locator(notebook)
    keep.check()
    newer = saved(STORE)
    newer["W1"].update(state="solo", stage=1)
    local.evaluate("([key, items]) => localStorage.setItem(key, JSON.stringify({version:1, items}))",
                   [STORE, newer])
    keep.uncheck()
    need(saved(STORE) == newer, "旧页误删了新记录")
    expect(local.locator(".review-error")).to_contain_text("本机记录已变化")
    local.once("dialog", lambda dialog: dialog.dismiss())
    keep.click()
    expect(keep).not_to_be_checked()
    expect(local.locator('[data-task="W1"]')).to_contain_text("需要重做")
    local.once("dialog", lambda dialog: dialog.accept())
    keep.check()
    expect(local.locator('[data-task="W1"]')).to_contain_text("独立答对")
    keep.uncheck()
    local.evaluate("k => localStorage.setItem(k, 'broken')", STORE)
    keep.click()
    expect(keep).not_to_be_checked()
    need(local.evaluate("k => localStorage.getItem(k)", STORE) == "broken", "覆盖了无法解析的副本")
    local.evaluate("k => localStorage.removeItem(k)", STORE)
    local.reload()
    local.locator(notebook).wait_for()
    local.evaluate("""([key, items]) => {
        localStorage.setItem(key, JSON.stringify({version:1, items}));
        dispatchEvent(new CustomEvent("progress-merged", {detail:{changed:[key]}}));
    }""", [STORE, newer])
    expect(keep).to_be_checked()
    expect(local.locator('[data-task="W1"]')).to_contain_text("独立答对")
    local.evaluate("""() => {
        localStorage.setItem("reading-library/retry/v1", '["M09-1"]');
        dispatchEvent(new CustomEvent("progress-merged", {detail:{changed:["reading-library.progress.v2"]}}));
    }""")
    need(not local.evaluate("quiz.retryIds()"), "其他备份操作误载了自测错题")
    local.evaluate("""() => dispatchEvent(new CustomEvent("progress-merged",
                    {detail:{changed:["reading-library/retry/v1"]}}))""")
    need(local.evaluate("quiz.retryIds()") == ["M09-1"], "本页合入的自测错题未生效")
    check_retry_storage(local, expect)
    need(not errors, str(errors))
    context.close()


def check_retry_storage(page, expect):
    key = "reading-library/retry/v1"
    page.evaluate("() => switchTab('quiz')")
    keep = page.locator(".quiz input[type=checkbox]")
    expect(keep).to_be_checked()
    # Rewrite and click in the same task so no intervening event masks a stale deletion.
    for raw in ('["M09-2"]', "broken", '{"unsupported":2}', '["M09-1","M99-4"]'):
        page.evaluate("""([key, raw]) => {
            localStorage.setItem(key, raw);
            document.querySelector('.quiz input[type=checkbox]').click();
        }""", [key, raw])
        expect(keep).not_to_be_checked()
        need(page.evaluate("key => localStorage.getItem(key)", key) == raw, "旧页移除或覆盖了错题编号")
        need(page.evaluate("quiz.retryIds()") == ["M09-1"], "意外改写了当前错题")
    page.evaluate("key => localStorage.setItem(key, '[\"M09-2\",\"M09-2\"]')", key)
    keep.check()
    need(page.evaluate("key => JSON.parse(localStorage.getItem(key))", key) == ["M09-1", "M09-2"],
         "有效旧编号与临时错题未去重合入")
    keep.uncheck()
    need(page.evaluate("key => localStorage.getItem(key)", key) is None, "未移除本人确认的错题编号")


def check_defer(page, expect, time):
    page.evaluate("""() => {
        for (const id of ["W1", "M01-1", "M01-2", "M01-3"]) reviewBook.mark(id, "retry");
    }""")
    queue = page.locator(".review-list > ol > li")
    later = page.locator(".review-list details")
    held = queue.first.get_attribute("data-task")
    queue.first.get_by_text("本次暂缓", exact=True).click()
    page.evaluate("id => reviewBook.mark(id, 'solo')", queue.first.get_attribute("data-task"))
    expect(queue).to_have_count(2)
    expect(later.locator(f'[data-task="{held}"]')).to_have_count(1)
    later.locator("summary").click()
    page.evaluate("() => dispatchEvent(new Event('focus'))")
    expect(later.get_by_text("恢复", exact=True)).to_be_visible()
    later.get_by_text("恢复", exact=True).click()
    expect(queue).to_have_count(3)
    page.evaluate("() => reviewBook.mark('W1.peak', 'retry')")
    for _ in range(4):
        queue.first.get_by_text("本次暂缓", exact=True).click()
    expect(queue).to_have_count(0)
    expect(later.get_by_text("恢复", exact=True).first).to_be_visible()
    time("2024-02-29")
    page.evaluate("() => dispatchEvent(new Event('focus'))")
    expect(queue).to_have_count(3)
    expect(later.get_by_text("恢复", exact=True)).to_have_count(0)
    time("2024-02-28")
    page.evaluate("""() => {
        for (const id of ["W1", "W1.peak", "M01-1", "M01-2", "M01-3"]) reviewBook.mark(id, "");
    }""")


def check_formal(page, log, expect):
    # Keep a formal review independently due even after a successful in-browser task.
    original = json.dumps(dict(id="W1", day="2024-03-30", score="2222", critical=False,
                               answer=False, evidence="private-evidence")) + "\n"
    log.write_text(original, encoding="utf-8")
    page.evaluate("""() => {
      dispatchEvent(new CustomEvent('lab-attempt', {detail:{task:'summarize',mode:'test',passed:true}}));
      switchTab('review');
    }""")
    item = page.locator('.review-row[data-task="W1"]')
    expect(item).to_have_count(1)
    expect(item).to_contain_text("次日重做")
    need("private-evidence" not in page.locator("#content").inner_text(), "暴露个人记录")
    item.get_by_text("打开路线任务", exact=True).click()
    expect(page.locator(".doc-path")).to_have_text(study.WEEKS)
    need(log.read_text(encoding="utf-8") == original, "错题本不应改写 study.py 记录")


def check_mistakes(browser, base, expect):
    page = browser.new_page(viewport={"width": 375, "height": 812}, service_workers="block")
    page.set_default_timeout(7000)
    page.goto(base)
    page.locator("#prose h1").wait_for()
    summarize = """def summarize(raw):
    ns = [int(t) for t in raw.split(",")]
    return len(ns), sum(ns), max(ns)"""
    peak = """def first_peak(raw):
    ns = [int(t) for t in raw.split(",")]
    return ns.index(max(ns)) + 1"""
    last = """def first_peak(raw):
    ns = [int(t) for t in raw.split(",")]
    best = 0
    for i in range(len(ns)):
        if ns[i] >= ns[best]:
            best = i
    return best + 1"""
    cases = [
        ("zero", "漏计零值", "17,0,21", summarize.replace('split(",")', 'split(",") if int(t) != 0'), summarize),
        ("empty", "把空项当零", "17,,21", summarize.replace("int(t)", 'int(t or "0")'), summarize),
        ("tie", "并列最大值取末次", "17,9,17", last, peak),
    ]

    def fail(task, raw, code):
        page.evaluate("task => switchTab('lab', true, task)", task)
        page.locator("#lab-code").fill(code)
        page.locator("#lab-input").fill(raw)
        page.locator("#lab-run").click()
        expect(page.locator("#lab-result")).to_have_attribute("data-ok", "false")
        page.evaluate("() => switchTab('review')")
        page.locator(".review-tabs").wait_for()

    def saved():
        return page.evaluate("k => localStorage.getItem(k)", STORE)

    for cause, label, raw, broken, correct in cases:
        task, key = ("first_peak", "W1.peak") if cause == "tie" else ("summarize", "W1")
        fail(task, raw, broken)
        row = page.locator(f'.review-row[data-task="{key}"]')
        expect(row).to_contain_text(label)
        if cause == "zero":
            need(saved() is None, "未启用保存却写入了错因")
            page.locator(".review-storage input").check()
        before = saved()
        item = json.loads(before)["items"][key]
        need(item["cause"] == cause and set(item) == {"state", "day", "help", "due", "stage", "cause"},
             "应仅新增错因编号")
        need(raw not in before and "def " not in before, "错题本写入原始作答")
        page.reload()
        expect(row).to_contain_text(label)
        row.get_by_text("练一道同类新题", exact=True).press("Enter")
        panel = page.locator("dialog.review-variant")
        value = panel.locator("code").inner_text()
        editor = panel.locator("textarea")
        check = panel.get_by_text("核对这组输入", exact=True)
        for code, verdict in ((broken, "这组未通过"), (correct, "这组通过")):
            editor.fill(code)
            check.press("Enter")
            expect(panel.locator(".review-verdict strong")).to_have_text(verdict)
        panel.get_by_text("换一组", exact=True).click()
        need(panel.locator("code").inner_text() != value, "换题未改变输入")
        expect(editor).to_have_value(correct)
        expect(panel.locator(".review-verdict")).to_be_empty()
        need(panel.evaluate("el => el.scrollWidth <= el.clientWidth + 1"), "窄屏同类题溢出")
        page.keyboard.press("Escape")
        expect(panel).to_have_count(0)
        need(saved() == before, "同类题覆盖原题或提前复测")

        # Check the triggering conditions independently of the generator.
        samples = page.evaluate("""cause => Array.from({length: 64}, (_,i) =>
            [reviewMistakes.generate(cause,i+1), reviewMistakes.generate(cause,i+1)])""", cause)
        need(len({a["input"] for a, _ in samples}) == len(samples), "样本重复")
        for a, b in samples:
            need(a == b and a["task"] == task, "题号无法复现")
            fields = a["input"].split(",")
            ns = [int(t or 0) for t in fields]
            if cause == "zero":
                need(ns.count(0) == 1 and "" not in fields, "新题没有零值")
            elif cause == "empty":
                need(fields.count("") == 1, "新题缺少空项")
            else:
                need(ns.count(max(ns)) == 2, "新题没有并列最大值")
    event = page.evaluate("""() => {
        let detail;
        window.addEventListener("lab-attempt", e => {detail = e.detail}, {once:true});
        reviewBook.gradeLesson("summarize", {
            input:"17,0,21", expected:"(3, 38, 21)", actual:"(2, 38, 21)", passed:false, reason:"wrong"
        });
        return detail;
    }""")
    need(set(event) == {"mode", "task", "passed", "reason"}, "讲义事件包含多余字段")
    need(json.loads(saved())["items"]["W1"]["cause"] == "zero", "讲义错因未在错题本内保留")
    fail("summarize", "17,0,21", "def summarize(raw): return None")
    expect(page.locator('.review-row[data-task="W1"]')).not_to_contain_text("练一道同类新题")
    page.locator(".review-storage input").uncheck()
    page.reload()
    page.locator(".review-tabs").wait_for()
    expect(page.get_by_text("练一道同类新题", exact=True)).to_have_count(0)
    need(saved() is None, "停用后仍保留错因")
    page.close()


def main():
    try:
        from playwright.sync_api import expect, sync_playwright
    except ImportError:
        raise SystemExit("此项选测需要 Playwright 和 Chromium。") from None
    assets = reader_assets.load(KB.parent / ".reader-cache")
    need(bool(assets), "请先运行 python3 reader.py --prepare-offline")
    with TemporaryDirectory() as folder, ThreadingHTTPServer(("127.0.0.1", 0), reader.Handler) as server, \
            patch.object(reader.Handler, "vendor", assets), patch.object(study, "date", Calendar), \
            patch.object(study, "LOG", Path(folder) / "test.jsonl"):
        base = f"http://localhost:{server.server_port}/"
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with sync_playwright() as driver:
                browser = driver.chromium.launch(executable_path=shutil.which("chromium"))
                page = browser.new_page(timezone_id="UTC", service_workers="block",
                                        viewport={"width": 390, "height": 820})
                page.set_default_timeout(6500)
                page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base)
                           else route.abort())
                errors = []
                page.on("pageerror", lambda e: errors.append(str(e)))
                check_mistakes(browser, base, expect)
                check_tabs(browser, base, expect)
                check(page, base, expect)
                check_formal(page, study.LOG, expect)
                browser.close()
                need(not errors, str(errors))
        finally:
            server.shutdown()
            thread.join()
    print("PASS 错题本去重、合并到期任务、跨日暂缓、提示与独立作答、延迟复测失误、跨页保存、自测错题保护与窄屏")


if __name__ == "__main__":
    main()
