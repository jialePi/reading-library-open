"""Exercise the home guide using a synthetic route, browser and calendar only."""
from datetime import datetime, timezone
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from threading import Thread
from unittest.mock import patch

from check_offline_reader import Server, offline_session
from check_review_book import Calendar, KB, need, quiz_bank, reader, reader_assets, study


def time(page, date):
    Calendar.current = date
    page.clock.set_fixed_time(datetime.fromisoformat(date).replace(hour=12, tzinfo=timezone.utc))


def home(page, target="G1", via=""):
    page.evaluate("""async goal => {
        learningGoal = goal;
        await loadDoc('README.md');
    }""", {"target": target, "via": via})
    page.locator(".learning-guide > details").wait_for()


def check_route(page, base, expect):
    time(page, "2024-02-28")
    page.goto(base)
    panel = page.locator(".learning-guide")
    summary = panel.locator(":scope > details > summary")
    lead = panel.locator(":scope > .guide-item")
    page.set_viewport_size({"width": 320, "height": 640})
    expect(summary).to_contain_text("W1 → G1")
    expect(page.locator(".due-list + .learning-guide")).to_have_count(1)
    expect(panel.locator(".guide-item")).to_have_count(0)
    summary.press("Enter")
    panel.locator(".guide-continue").press("Enter")
    expect(page.locator(".doc-path")).to_have_text("零基础前四周学习路线.md")
    need(not page.evaluate("insights.firstAttempts().length"), "浏览不应计为首答")

    page.evaluate("""() => {
      for (const passed of [false, false]) dispatchEvent(new CustomEvent("lab-attempt",
          {detail:{task:"first_peak", mode:"test", passed}}));
      insights.seen("M02-1");
      insights.firstAttempts()[0].state = "solo";
    }""")
    home(page)
    expect(lead).to_have_attribute("data-task", "W1.peak")
    expect(lead).to_contain_text("首答独立通过 0/1")
    need(len(page.evaluate("insights.firstAttempts()")) == 1, "未提交的题不应计入首答")
    for width, height in ((320, 640), (390, 844)):
        page.set_viewport_size({"width": width, "height": height})
        home(page)
        expect(page.locator(".learning-guide + .hero")).to_have_count(1)
        expect(lead.locator("button")).to_be_in_viewport(ratio=1)
        lead.locator("button").click()
        expect(page.locator('[data-method="first_peak"]')).to_have_attribute("aria-pressed", "true")
    page.set_viewport_size({"width": 1280, "height": 800})
    page.evaluate("""() => {
      dispatchEvent(new CustomEvent("lab-attempt", {detail:{task:"first_peak", mode:"test", passed:true}}));
      reviewBook.mark("G3.fast","solo");
      reviewBook.mark("M12-1","retry");
      reviewBook.mark("M29-1","retry");
    }""")
    home(page)
    expect(lead).to_have_count(0)
    expect(panel.locator('[data-task="W1.peak"]')).to_have_count(0)
    for via in ("M12", "M29"):
        home(page, "P6", via)
        expect(lead).to_have_attribute("data-task", via + "-1")
        summary.press("Space")
        expect(panel).to_contain_text("目标 P6 经 " + via)
        expect(panel.locator(".guide-continue")).to_contain_text("补 " + via + " 的先修")
    lead.locator("button").click()
    question = quiz_bank.read_bank(study.curriculum())["M29"][0]
    expect(page.locator(".quiz-prompt")).to_have_text(question["prompt"])

    time(page, "2024-02-29")
    page.evaluate("""() => {
      reviewBook.mark("G3.fast","retry");
      reviewBook.mark("W1","retry");
    }""")
    home(page, "G3")
    expect(lead).to_have_attribute("data-task", "G3.fast")
    expect(lead).to_contain_text("复测失误")
    summary.press("Enter")
    for width in (320, 390, 768, 1280):
        page.set_viewport_size({"width": width, "height": 768})
        page.evaluate("() => document.documentElement.classList.toggle('day')")
        need(page.evaluate("""() => ['main', '.learning-guide'].every(s => {
            const el = document.querySelector(s); return el.scrollWidth <= el.clientWidth + 1;
        })"""), f"学习建议过宽 {width}")

    # An exercise and a formal retest of the same ID must retain separate actions.
    record = json.dumps(dict(day="2024-02-28", id="W1", evidence="synthetic", score="2222",
                             critical=False, answer=False))
    study.LOG.write_text(record, encoding="utf-8")
    page.set_viewport_size({"width": 320, "height": 640})
    home(page, "G3")
    expect(lead).to_have_count(0)
    expect(page.locator(".due-list + .learning-guide")).to_have_count(1)
    expect(page.locator(".hero .overline")).to_contain_text("优先复测")
    summary.press("Enter")
    first = panel.locator(".guide-item").first
    expect(first).to_have_attribute("data-task", "W1")
    expect(panel.locator('[data-task="W1"]')).to_have_count(1)
    expect(first.locator("button")).to_have_count(2)
    first.locator("button").first.click()
    expect(page.locator(".doc-path")).to_have_text("零基础前四周学习路线.md")
    need(study.LOG.read_text(encoding="utf-8") == record, "复测跳转不得更改正式记录")
    study.LOG.unlink()
    need(not page.evaluate("Object.keys(localStorage)"), "默认不得写入学习记录")
    print("PASS 首页冷启动、7 天首答、换目标与分支、先修、手机首屏一键重练、复测冲突、键盘和窄屏")


def check_sources(page, base, expect):
    time(page, "2024-02-28")
    page.goto(base)
    panel = page.locator(".learning-guide")
    lead = panel.locator(":scope > .guide-item")
    panel.locator("summary").first.wait_for()
    page.evaluate("""() => {
      insights.attempt("M05-2", false);
      insights.attempt("M05-2", true);
      insights.attempt("M05-1", true);
      insights.seen("W1");
      reviewBook.mark("W1","solo");
    }""")
    home(page, "M05")
    expect(lead).to_have_attribute("data-task", "M05-2")
    expect(lead).to_contain_text("首答未独立通过")
    expect(panel.locator('[data-task="M05-1"]')).to_have_count(0)
    expect(panel.locator('[data-task="W1"]')).to_have_count(0)
    time(page, "2024-02-29")
    page.evaluate("""() => {
      insights.attempt("M05-2", true);
      reviewBook.mark("M05.k1","retry");
    }""")
    home(page, "M05")
    expect(panel.locator('[data-task="M05-2"]')).to_have_count(0)
    expect(lead).to_have_attribute("data-task", "W1")
    expect(lead).to_contain_text("借助提示")
    page.evaluate("reviewBook.mark('W1','solo')")
    home(page, "M05")
    lead.locator("button").click()
    page.locator(".drill-check").first.wait_for()
    page.evaluate("insights.attempt('M01-1', false)")
    time(page, "2024-03-07")
    home(page)
    expect(panel.locator('[data-task="M01-1"]')).to_have_count(0)
    expect(lead).to_have_attribute("data-task", "W1")
    need(not page.evaluate("Object.keys(localStorage)"), "练习统计不得自动开启保存")
    print("PASS 单独首答、只看解答、同日提示、过期记录、到期任务与精练跳转")


def check_algorithms(page, base, expect):
    time(page, "2024-02-28")
    page.goto(base)
    panel = page.locator(".learning-guide")
    panel.locator("summary").first.wait_for()
    page.evaluate("""() => {
      for (const id of ["graph", "graph_extra"]) {
        learningGuide.algorithm(id, "helped");
        learningGuide.algorithm(id, "retry");
        learningGuide.algorithm(id, "solo");
      }
      learningGuide.algorithm("graph_extra", "retry");
      learningGuide.algorithm("unknown", "solo");
      learningGuide.algorithm("tree", "opened");
    }""")
    home(page, "G3")
    expect(panel.locator(".guide-item")).to_have_count(1)
    expect(panel.locator(".guide-item")).to_have_attribute("data-task", "graph_extra")
    expect(panel.locator(".guide-item")).to_contain_text("数最短路")
    page.set_viewport_size({"width": 390, "height": 844})
    expect(panel.locator(".guide-go")).to_be_in_viewport(ratio=1)
    panel.locator(".guide-go").press("Enter")
    expect(page.locator('.ll-tabs [data-task="graph_extra"]')).to_have_attribute("aria-pressed", "true")
    expect(page.locator("#editor textarea").first).to_be_visible()
    page.evaluate("learningGuide.algorithm('graph_extra', 'solo')")
    home(page, "G3")
    expect(panel.locator(".guide-item")).to_have_count(0)
    time(page, "2024-02-29")
    home(page, "G3")
    panel.locator("summary").first.press("Enter")
    for key in ("graph", "graph_extra"):
        card = panel.locator(f'[data-task="{key}"]')
        expect(card).to_contain_text("借助提示")
        expect(card).to_contain_text("首答独立通过 0/1")
    need(not page.evaluate("insights.firstAttempts().length || localStorage.length"),
         "不能写入跨页面统计或保存算法记录")
    page.reload()
    panel.locator("summary").first.wait_for()
    expect(panel.locator(".guide-item")).to_have_count(0)
    print("PASS 算法原题与变式分别安排、求助后当日通过、重复提交去重、刷新即清")


def check_order(page, base, expect):
    time(page, "2024-02-28")
    page.goto(base)
    panel = page.locator(".learning-guide")
    panel.locator("summary").first.wait_for()
    page.evaluate("insights.attempt('G1.peaks', false)")
    time(page, "2024-02-29")
    exercises = ["W1", "W1.peak", "G1", "G1.peaks", "W2.counts", "W4.batch", "P3.rs",
                 "M26.pd", "M02.k3", "M12-1", "M29-2", "G3.fast"]
    page.evaluate("""ids => {
      for (const id of ids) {
        insights.attempt(id, false);
        reviewBook.mark(id, "retry");
      }
      for (const model of algorithmModels) {
        learningGuide.algorithm(model.id, "retry");
        learningGuide.algorithm(model.id + "_extra", "retry");
      }
    }""", exercises)
    home(page)
    expect(panel.locator(":scope > .guide-item")).to_have_attribute("data-task", "G1.peaks")
    expect(panel.locator(":scope > .guide-item")).to_contain_text("首答独立通过 0/2")
    for detail in panel.locator("summary").all():
        detail.press("Enter")
    items = panel.locator(".guide-item")
    expect(items).to_have_count(len(exercises) + 10)
    need(items.evaluate_all("nodes => new Set(nodes.map(el => el.dataset.task)).size === nodes.length"),
         "出现重复推荐")
    for width in (320, 375, 720, 1280):
        page.set_viewport_size({"width": width, "height": 800})
        page.evaluate("() => document.documentElement.classList.toggle('day')")
        need(panel.evaluate("""root => [root, ...root.querySelectorAll(".guide-line,button,summary")]
             .every(el => el.clientWidth && el.scrollWidth <= el.clientWidth + 1)"""),
             f"多条练习内容未展示或过宽 {width}")
    home(page, "all")
    expect(panel.locator(".guide-item")).to_have_count(len(exercises) + 10)
    expect(panel).not_to_contain_text("路线外")
    print("PASS 同类练习按首答失误排序、22 项并存、展开与两种主题多尺寸布局")


def check_unavailable(page, base, expect):
    page.route("**/api/plan?*", lambda route: route.fulfill(json={"error": "synthetic"}))
    page.route("**/api/quiz", lambda route: route.abort())
    page.goto(base)
    panel = page.locator(".learning-guide")
    expect(panel).to_contain_text("路线暂不可用")
    page.evaluate("reviewBook.mark('W1.peak', 'retry')")
    home(page)
    expect(panel).to_contain_text("自测题库暂不可用")
    panel.locator(".guide-go").click()
    expect(page.locator('[data-method="first_peak"]')).to_have_attribute("aria-pressed", "true")
    print("PASS 路线与题库均不可用时仍可打开本页编程错题")


def check_offline(page, base, expect):
    page.goto(base)
    with offline_session(page):
        panel = page.locator(".learning-guide")
        expect(panel).to_contain_text("离线")
        page.evaluate("reviewBook.mark('M02-2','retry')")
        home(page, "M02")
        panel.locator(".guide-go").click()
        prompt = quiz_bank.read_bank(study.curriculum())["M02"][1]["prompt"]
        expect(page.locator(".quiz-prompt")).to_have_text(prompt)
    print("PASS 断网冷启动、中性路线与离线题库跳转")


def main():
    from playwright.sync_api import expect, sync_playwright
    assets = reader_assets.load(KB.parent / ".reader-cache")
    need(assets, "请先运行 python3 reader.py --prepare-offline")
    with TemporaryDirectory() as tmp, patch.object(study, "LOG", Path(tmp) / "test.jsonl"), \
            patch.object(study, "date", Calendar), patch.object(reader, "DB_PATH", Path(tmp) / "unused.db"), \
            patch.object(Server, "vendor", assets), ThreadingHTTPServer(("127.0.0.1", 0), Server) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with sync_playwright() as driver:
                browser = driver.chromium.launch(executable_path=shutil.which("chromium"))
                for run in (check_route, check_sources, check_algorithms, check_order, check_unavailable, check_offline):
                    workers = "allow" if run is check_offline else "block"
                    page = browser.new_page(timezone_id="UTC", service_workers=workers)
                    page.set_default_timeout(10000)
                    errors = []
                    page.on("pageerror", lambda error: errors.append(str(error)))
                    run(page, f"http://localhost:{server.server_port}/", expect)
                    page.close()
                    need(not errors, str(errors))
                browser.close()
        finally:
            server.shutdown()
            thread.join()


if __name__ == "__main__":
    main()
