"""Exercise the weekly reader dashboard with synthetic answers and calendar dates."""
from datetime import datetime, timezone
from http.server import ThreadingHTTPServer
from pathlib import Path
import json
import shutil
from tempfile import TemporaryDirectory
from threading import Thread
from unittest.mock import patch

from check_review_book import Calendar, KB, need, quiz_bank, reader, reader_assets, study

KEY = "reading-library.insights.v1"


def check(page, base, expect):
    def time(day):
        Calendar.current = day
        page.clock.set_fixed_time(datetime.fromisoformat(day).replace(hour=12, tzinfo=timezone.utc))

    def show():
        page.locator("[data-nav=insights]").click()
        page.locator(".insight-tasks h2").wait_for()

    def totals(*expected):
        expect(page.locator(".insight-totals dd:first-of-type")).to_have_text(list(expected))

    def test(result, mode="test", task="first_peak"):
        page.evaluate("""([passed, mode, task]) => dispatchEvent(new CustomEvent("lab-attempt",
          {detail:{task, passed, mode, code:"secret-code", input:"private-input"}}))""",
                      [result, mode, task])

    def stored():
        return page.evaluate("key => localStorage.getItem(key)", KEY)

    def answer(key, correct=True):
        code, index = key.split("-")
        q = quiz_bank.read_bank(study.curriculum())[code][int(index) - 1]
        page.evaluate("key => quiz.openModule(key)", key)
        choice = q["options"][(q["answer"] + int(not correct)) % 3]
        page.locator(".quiz-choices span").get_by_text(choice, exact=True).click()
        page.locator(".quiz-feedback").wait_for()

    time("2024-02-28")
    page.goto(base)
    page.locator(".today").wait_for()

    # Both W1 exercises share one answer page. Seeing it after a failed
    # attempt must not demote the other exercise already solved independently.
    test(False)
    test(True, task="summarize")
    page.evaluate("() => loadDoc('answers/study_minutes.md', false, '独立任务与迁移题')")
    test(True)
    need(page.evaluate("reviewBook.labState('first_peak')") == "helped", "先失败再看答案仍算独立通过")
    need(page.evaluate("reviewBook.labState('summarize')") == "solo", "连带改写了另一题的独立通过")
    answer("M01-1", False)
    answer("M01-2", False)
    answer("M01-2")
    page.evaluate("() => loadDoc('知识体系补全/随堂自测.md')")
    for n in (1, 2):
        page.locator("#prose summary", has_text=f"核对第 {n} 题").first.click()
    answer("M01-1")
    states = page.evaluate("""() => Object.fromEntries(reviewBook.collect(null, [], reviewBook.today())
                          .map(t => [t.id, t.state]))""")
    need(states["M01-1"] == "helped" and states["M01-2"] == "solo", "看解析与独立订正混淆")
    show()
    totals("—", "25%", "0 次")
    need(stored() is None, "未同意保存时不得写入首答记录")
    page.evaluate("() => history.replaceState(null, '')")
    page.reload()
    page.locator(".today").wait_for()
    show()
    totals("—", "—", "—")
    minutes = page.locator(".insights input[type=number]")
    for value in ("12", "30"):
        minutes.fill(value)
        minutes.press("Enter")
    totals("30 分钟", "—", "—")
    need(stored() is None, "默认不得保存统计")
    page.locator(".insights input[type=checkbox]").check()
    page.evaluate("() => loadDoc('answers/study_minutes.md', false, '填空与修改')")
    expect(page.locator(".doc-path")).to_have_text("answers/study_minutes.md")
    need("W1" not in stored(), "填空参考不应影响独立编程任务")
    page.locator("[data-nav=lab]").click()
    page.locator("#lab-answer").click()
    expect(page.locator(".doc-path")).to_have_text("answers/study_minutes.md")
    show()
    totals("30 分钟", "—", "—")
    test(True, "run")
    show()
    totals("30 分钟", "—", "—")
    test(True)
    test(True)
    answer("M01-1")
    answer("M01-1")
    answer("M01-2", False)
    answer("M01-2")
    show()
    totals("30 分钟", "33%", "0 次")
    expect(page.locator(".insight-note").nth(1)).to_have_text("1 / 3 题次")
    time("2024-02-29")
    minutes.fill("10")
    minutes.press("Enter")
    totals("40 分钟", "33%", "0 次")
    test(True)
    page.evaluate("() => loadDoc('知识体系补全/随堂自测.md')")
    page.locator("#prose summary", has_text="核对第 1 题").first.click()
    answer("M01-1")
    show()
    totals("40 分钟", "40%", "0 次")
    minutes.fill("0")
    minutes.press("Enter")
    expect(page.locator(".insight-note").first).to_have_text("已填写 2 天")
    time("2024-03-01")
    test(False)
    show()
    totals("30 分钟", "33%", "0 次")
    task = page.locator('.insight-tasks [data-task="W1.peak"]')
    expect(task).to_have_count(1)
    expect(task).to_contain_text("复测失误")
    task.press("Enter")
    expect(page.locator('[data-method="first_peak"]')).to_have_attribute("aria-pressed", "true")
    page.locator("#lab-test").click()
    page.get_by_text("给我一条提示", exact=True).click()
    page.evaluate("() => drills.open('M05','k1')")
    page.locator("#prose summary", has_text="先想一步").first.click()
    show()
    totals("30 分钟", "33%", "2 次")
    page.locator('.insight-tasks [data-task="M05.k1"]').click()
    expect(page.locator(".doc-path")).to_have_text("知识体系补全/精练/M05.md")
    answer("M09-2", False)
    show()
    page.locator('.insight-tasks [data-task="M09-2"]').click()
    expect(page.locator(".quiz-prompt")).to_have_text(quiz_bank.read_bank(study.curriculum())["M09"][1]["prompt"])
    show()
    totals("30 分钟", "29%", "2 次")
    for width in (320, 390, 820, 1280):
        page.set_viewport_size({"width": width, "height": 820})
        need(page.evaluate("""() => ['main','body'].every(s => {
              const el = document.querySelector(s); return el.scrollWidth <= el.clientWidth + 1;
            })"""), f"统计页过宽 {width}")
    page.reload()
    totals("30 分钟", "29%", "2 次")
    need("secret" not in stored() and "private" not in stored(), "不得保留代码和输入")
    time("2024-03-06")
    page.reload()
    totals("0 分钟", "25%", "2 次")
    need("2024-02-28" not in json.loads(stored()), "重新打开后应清理过期统计")
    page.evaluate("() => dispatchEvent(new CustomEvent('lab-hint', {detail:{task:'first_peak'}}))")
    test(True)
    show()
    totals("0 分钟", "20%", "3 次")
    page.locator(".insights input[type=checkbox]").uncheck()
    need(stored() is None, "关闭后仍保留持久记录")
    page.reload()
    totals("—", "—", "—")
    # A missing target may belong inside the list. Trying one input and
    # asking for a hint must not be counted as a full programming self-test.
    page.evaluate("() => switchTab('lab', true, 'equal_range')")
    page.locator("#lab-code").fill("def equal_range(a, x): return len(a), len(a)")
    page.locator("#lab-input").fill("[1, 2, 2, 2, 5], 3")
    page.locator("#lab-run").click()
    expect(page.locator("#lab-result dd").nth(1)).to_have_text("(4, 4)")
    page.get_by_text("给我一条提示", exact=True).click()
    expect(page.locator("#lab-coach")).to_contain_text("插入位置")
    page.locator("#lab-input").fill("[1, 2, 2, 2, 5], 6")
    page.locator("#lab-run").click()
    expect(page.locator("#lab-result dd").nth(1)).to_have_text("(5, 5)")
    show()
    totals("—", "—", "1 次")
    page.locator(".insight-options summary").click()
    expect(page.locator(".insight-options details")).to_contain_text("编程关卡的整组自测")
    page.evaluate("() => switchTab('lab', true, 'equal_range')")
    page.locator("#lab-test").click()
    expect(page.locator("#lab-result")).to_contain_text("组未通过")
    show()
    expect(page.locator(".insight-note").nth(1)).to_have_text("0 / 1 题次")
    page.reload()
    totals("—", "—", "—")
    # A passed browser task must not hide a formal W1 review with the same ID.
    original = json.dumps(dict(id="W1", day="2024-03-05", score="2222", critical=False,
                               answer=False, evidence="private-evidence")) + "\n"
    study.LOG.write_text(original, encoding="utf-8")
    page.evaluate("""() => dispatchEvent(new CustomEvent("lab-attempt",
        {detail:{task:"summarize", passed:true, mode:"test"}}))""")
    show()
    formal = page.locator('.insight-tasks [data-task="W1"]')
    expect(formal).to_contain_text("次日重做")
    formal.click()
    expect(page.locator(".doc-path")).to_have_text(study.WEEKS)
    need(study.LOG.read_text(encoding="utf-8") == original, "统计修改了正式记录")


def check_shared_minutes(browser, base, expect):
    """Only the edited date can conflict. A new saved profile must not opt in a stale tab."""
    ctx = browser.new_context(timezone_id="UTC", service_workers="block")
    ctx.set_default_timeout(5000)
    ctx.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
    errors = []
    def tab():
        p = ctx.new_page()
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.clock.set_fixed_time(datetime(2024, 3, 6, 23, 59, tzinfo=timezone.utc))
        p.goto(base)
        p.locator(".today").wait_for()
        p.locator("[data-nav=insights]").click()
        p.locator(".insight-tasks h2").wait_for()
        return p

    def record(p, value):
        minutes = p.get_by_label("净学习时间")
        minutes.fill(value)
        minutes.press("Enter")

    owner, temporary = tab(), tab()
    label = "在此浏览器保留近七天统计"
    record(temporary, "55")
    owner.get_by_label(label).check()
    record(owner, "10")
    other = tab()
    date = other.get_by_label("记录日期")
    minutes = other.get_by_label("净学习时间")
    expect(minutes).to_have_value("10")
    date.select_option("2024-03-05")
    minutes.fill("25")
    record(owner, "12")
    expect(other.locator(".insight-totals")).to_contain_text("12 分钟")
    expect(date).to_have_value("2024-03-05")
    expect(minutes).to_have_value("25")
    minutes.press("Enter")
    expect(owner.locator(".insight-totals")).to_contain_text("37 分钟")
    minutes.fill("0")
    owner.get_by_label("记录日期").select_option("2024-03-05")
    record(owner, "35")
    expect(other.locator(".insight-totals")).to_contain_text("47 分钟")
    expect(minutes).to_have_value("0")
    other.once("dialog", lambda dialog: dialog.dismiss())
    minutes.press("Enter")
    expect(minutes).to_have_value("0")
    expect(owner.get_by_label("净学习时间")).to_have_value("35")
    other.once("dialog", lambda dialog: dialog.accept())
    minutes.press("Enter")
    expect(owner.get_by_label("净学习时间")).to_have_value("0")
    expect(temporary.get_by_label(label)).not_to_be_checked()
    expect(temporary.get_by_label("净学习时间")).to_have_value("55")
    temporary.once("dialog", lambda dialog: dialog.dismiss())
    temporary.get_by_label(label).click()
    expect(temporary.get_by_label(label)).not_to_be_checked()
    expect(temporary.get_by_label("净学习时间")).to_have_value("55")
    temporary.once("dialog", lambda dialog: dialog.accept())
    temporary.get_by_label(label).click()
    expect(temporary.get_by_label("净学习时间")).to_have_value("12")
    # A draft typed before midnight belongs to the original calendar day.
    date.select_option("2024-03-06")
    minutes.fill("40")
    other.clock.set_fixed_time(datetime(2024, 3, 7, 0, 1, tzinfo=timezone.utc))
    minutes.press("Enter")
    saved = json.loads(other.evaluate("key => localStorage.getItem(key)", KEY))
    need("2024-03-07" not in saved and saved["2024-03-06"]["minutes"] == 40, "跨夜草稿记错日期")
    minutes.fill("13")
    owner.get_by_label(label).uncheck()
    expect(other.get_by_label(label)).not_to_be_checked()
    expect(minutes).to_have_value("13")
    minutes.press("Enter")
    need(other.evaluate("key => localStorage.getItem(key)", KEY) is None, "旧页恢复了已取消的统计")
    # A change can arrive after this tab last rendered and before storage fires.
    # Reproduce that ordering synchronously, without relying on cross-process timing.
    for replacement in (json.dumps({"2024-03-06": {"minutes": 95, "first": {}, "hints": 0}}),
                        "{truncated"):
        other.get_by_label(label).check()
        other.evaluate("""([key, value]) => {
            localStorage.setItem(key, value);
            document.querySelector(".insight-options input").click();
        }""", [KEY, replacement])
        expect(other.get_by_label(label)).not_to_be_checked()
        expect(other.locator(".insight-message")).to_contain_text("已变化")
        record(other, "20")
        need(other.evaluate("key => localStorage.getItem(key)", KEY) == replacement,
             "取消保存的旧页不应删除或改写新统计")
        other.evaluate("key => localStorage.removeItem(key)", KEY)
    need(not errors, str(errors))
    ctx.close()
    print("PASS 学习时间跨页编辑、替换、临时统计、取消保存、保留更新及跨夜提交")


def main():
    from playwright.sync_api import expect, sync_playwright
    assets = reader_assets.load(KB.parent / ".reader-cache")
    need(assets, "请先运行 python3 reader.py --prepare-offline")
    with TemporaryDirectory() as tmp, patch.object(study, "LOG", Path(tmp) / "test.jsonl"), \
            patch.object(study, "date", Calendar), patch.object(reader.Handler, "vendor", assets), \
            ThreadingHTTPServer(("127.0.0.1", 0), reader.Handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with sync_playwright() as driver:
                browser = driver.chromium.launch(executable_path=shutil.which("chromium"))
                check_shared_minutes(browser, f"http://localhost:{server.server_port}/", expect)
                page = browser.new_page(timezone_id="UTC", service_workers="block")
                page.set_default_timeout(6000)
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                check(page, f"http://localhost:{server.server_port}/", expect)
                browser.close()
                need(not errors, str(errors))
        finally:
            server.shutdown()
            thread.join()
    print("PASS 学习统计、跨日首答、提示与答案、复测失误、薄弱项跳转、隐私和窄屏")


if __name__ == "__main__":
    main()
