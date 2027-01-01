"""Test the real installation, offline boot, service worker update and on-device hints."""
from contextlib import contextmanager
from http.server import ThreadingHTTPServer
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from unittest.mock import patch
from urllib.parse import urlsplit

from project_checks import KB, need

sys.path.insert(0, str(KB.parent))
import reader
import reader_assets
import study

WEEK = "topics/Python 与数据科学/从输入到可验证的小程序.md"
SAVED = ["reading-library/section/v1", "reading-library.lab.v1", "reading-library.review.v1"]


class Server(reader.Handler):
    offline = False
    upgrade = False
    wrong_service = False
    broken_pack = False

    def do_GET(self):
        if Server.offline:
            self.close_connection = True
            return
        if self.path == "/api/reader-status" and Server.wrong_service:
            self.send_json({"status": "ok"})
            return
        if self.path == "/offline-pack" and Server.broken_pack:
            self.send_error(503)
            return
        super().do_GET()

    def worker_manifest(self):
        release, paths = super().worker_manifest()
        return ("upgrade-" + release if Server.upgrade else release), paths


@contextmanager
def offline_session(page):
    """Deny the service worker loopback access as well as taking the page offline."""
    page.wait_for_function("navigator.serviceWorker.controller !== null")
    # Some Chromium builds still send worker fetches to localhost after
    # set_offline. A worker-controlled navigation alone proves only shell caching.
    with patch.object(Server, "offline", True):
        page.context.set_offline(True)
        need(page.reload().from_service_worker, "未从缓存启动")
        need(page.evaluate("""async () => {
            const r = await fetch('/api/plan?target=all', {cache:'no-store'});
            return r.ok && (await r.json()).offline === true;
        }"""), "服务工作线程未回退到离线课程")
        yield


def check_layout(page, expect):
    for width in (320, 375, 768, 1200):
        page.set_viewport_size({"width": width, "height": 810})
        page.evaluate("() => document.fonts.ready.then(() => new Promise(requestAnimationFrame))")
        need(page.evaluate("""() => ['main','body'].every(s => {
              const el = document.querySelector(s); return el.scrollWidth <= el.clientWidth + 1;
            })"""), f"{width} 宽度页面溢出")
        expect(page.locator("h1").first).to_be_visible()


def check_local_places(browser, base, expect):
    """Copy only stable, built-in positions and recover them in empty profiles."""
    from urllib.parse import unquote

    lesson = "知识体系补全/算法推演/window.md"
    section = "为什么不用回头"
    for width in (375, 1280):
        viewport = {"width": width, "height": 812}
        page = browser.new_page(viewport=viewport)
        page.add_init_script("""Object.defineProperty(navigator, 'clipboard',
            {value:{writeText: async v => window.copied = v}})""")
        page.goto(base)

        def copy(button, expected):
            page.evaluate("window.copied = null")
            button.press("Enter")
            page.wait_for_function("!!window.copied")
            url = page.evaluate("window.copied")
            need(unquote(url) == base + "#study?" + expected, f"定位地址不符 {expected}")
            expect(page.locator("#place-feedback")).to_contain_text("本机阅读器")
            need(page.evaluate("""['body','main'].every(s => {
                const el = document.querySelector(s); return el.scrollWidth <= el.clientWidth + 1;
            })"""), f"{width} 定位链接造成溢出")
            return url

        page.get_by_role("button", name="查看课程地图", exact=True).first.click()
        page.locator(".kg-map select").first.select_option("M10")
        atlas = copy(page.locator(".kg-copy"), "map=M10")
        page.evaluate("path => loadDoc(path)", lesson)
        page.locator(".doc-nav select").select_option(label=section)
        expect(page.get_by_role("heading", name=section)).to_be_focused()
        page.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
        doc = copy(page.get_by_role("button", name="复制本节链接"), f"doc={lesson}&section={section}")
        page.evaluate("() => algorithmStudio.open('window')")
        page.locator(".alg-seek").press("ArrowRight")
        trace = copy(page.get_by_text("复制推演链接", exact=True), "trace=window&preset=连续收缩&step=2")
        page.locator(".alg-edit").click()
        page.locator(".alg-data input").first.fill("9,2,3")
        page.locator(".alg-data .alg-main").click()
        custom = page.get_by_text("仅复制入口（不含输入）", exact=True)
        entry = copy(custom, "trace=window")
        page.evaluate("() => {navigator.clipboard.writeText = async () => {throw Error('denied')}}")
        custom.press("Enter")
        expect(page.get_by_label("手动复制本机定位链接")).to_have_value(entry)
        page.close()

        for link in (atlas, doc, trace):
            page = browser.new_page(viewport=viewport)
            page.goto(link)

            def verify():
                if link == atlas:
                    expect(page.locator(".kg-map select").first).to_have_value("M10")
                    expect(page.locator(".kg-map select").first).to_be_focused()
                elif link == doc:
                    expect(page.get_by_role("heading", name=section)).to_be_focused()
                    expect(page.locator(".doc-nav select")).to_have_value(section)
                else:
                    expect(page.locator(".alg-picker option:checked")).to_have_text("示例 · 连续收缩")
                    expect(page.locator(".alg-seek")).to_have_value("1")
                    expect(page.locator(".alg-seek")).to_be_focused()

            verify()
            page.reload()
            verify()
            page.evaluate("() => switchTab('search')")
            page.go_back()
            verify()
            page.go_forward()
            expect(page.locator("#q")).to_be_visible()
            page.go_back()
            verify()
            page.close()

    page = browser.new_page()
    page.goto(base)
    page.locator("#prose h1").first.wait_for()
    page.evaluate("""() => {
        localStorage.setItem(goalKey, JSON.stringify({target:"P6", via:"M29"}));
        localStorage.setItem(bookmarkKey, JSON.stringify({path:"README.md", title:"学习首页", fragment:""}));
        localStorage.setItem("reading-library.drills.v1", JSON.stringify({
            version:1, items:{"M10.k1":{state:"retry", day:"2026-01-01"}}
        }));
    }""")
    page.reload()
    page.locator("#prose h1").first.wait_for()
    need(page.evaluate("learningGoal") == {"target": "P6", "via": "M29"}, "学习目标未载入")
    before = page.evaluate("JSON.stringify([learningGoal, localStorage])")
    page.goto(atlas)
    expect(page.locator(".kg-map select").first).to_have_value("M10")
    page.goto(base + f"#study?doc={lesson}&section=独立题")
    expect(page.get_by_role("heading", name="独立题", exact=True)).to_be_focused()
    expect(page.locator("#prose details[open]")).to_have_count(0)
    need(page.evaluate("JSON.stringify([learningGoal, localStorage])") == before, "定位改写目标或记录")
    for params, warning in [
        ("map=M99", "失效"), (f"doc={lesson}&section=旧标题", "小节已改名"),
        ("trace=window&preset=连续收缩&step=999", "步数越界"),
        ("doc=answers/拆分.md", "不在当前课程包"), ("doc=../local.md", "不在当前课程包"),
        ("map=M10&map=M26", "无效"),
    ]:
        page.goto(base + "#study?" + params)
        expect(page.locator("#place-feedback")).to_contain_text(warning)
        if params.startswith("trace"):
            expect(page.locator(".alg-seek")).to_have_value("0")
    page.close()
    print("PASS 本机定位链接，空白档案、刷新、历史、隐私、失效回退及剪贴板拒绝")


def week(page, expect):
    page.evaluate("path => loadDoc(path)", WEEK)
    link = page.get_by_text("逐项试这三组输入", exact=True)
    link.scroll_into_view_if_needed()
    link.click()
    page.locator("#resume").click()
    expect(link).to_be_in_viewport()
    add = page.locator("#week-add")
    add.press("Control+Enter")
    expect(page.locator(".mini-lab pre").first).to_have_text("25\n7")
    loop = page.locator("#week-loop")
    page.get_by_text("回到编辑框", exact=True).last.click()
    expect(loop).to_be_focused()
    loop.press("Control+Enter")
    output = page.locator(".mini-lab pre").last
    expect(output).to_contain_text("没有填")
    source = loop.input_value().replace("____", "1", 1).replace("____", "minutes")
    loop.fill(source)
    loop.press("Control+Enter")
    expect(output).to_have_text("(3, 8)")
    loop.fill(source.replace("8,0,0", "0,,8"))
    loop.press("Control+Enter")
    expect(output).to_contain_text("第 2 项出错。检查空项")
    check_layout(page, expect)


def coach(page, expect):
    page.locator("[data-nav=lab]").click()
    page.locator('[data-method="first_peak"]').click()
    editor = page.locator("#lab-code")
    panel = page.locator("#lab-coach")
    for value, clue in ((3, "覆盖"), (0, "第几项")):
        editor.fill(f"def first_peak(raw):\n    return {value}")
        page.locator("#lab-input").fill("8,3,8")
        expect(panel).to_be_empty()
        editor.press("Control+Enter")
        expect(page.locator("#lab-result")).to_have_attribute("data-ok", "false")
        expect(panel).not_to_contain_text(clue)
        panel.locator(".coach-action").click()
        expect(panel).to_contain_text(clue)
        expect(panel).not_to_contain_text("def ")
        expect(panel).not_to_contain_text("return")
        if value:
            panel.locator(".coach-try button").click()
            expect(page.locator("#lab-input")).to_have_value("2,9,1,9")
            need(editor.input_value().endswith("return 3"), "提示覆盖作答")
            expect(panel).to_contain_text("上一次输入")
            expect(panel).to_contain_text("预期 1，实际 3")
            expect(panel).to_contain_text(clue)
            page.locator("#lab-input").press("Enter")
            expect(page.locator("#lab-result")).to_have_attribute("data-ok", "false")
        else:
            expect(panel.locator(".coach-try code")).to_have_text('"1,8"')
    page.locator("#lab-keep").check()
    panel.get_by_text("回看对应讲义", exact=True).click()
    expect(page.locator(".doc-path")).to_have_text(WEEK)
    expect(page.locator("#填空与修改")).to_be_in_viewport()
    page.locator("#bookmark").click()
    page.locator("#save-place").click()
    page.keyboard.press("Escape")
    page.locator("[data-nav=review]").click()
    page.locator(".review-storage input").check()


def check_practice_path(browser, base, expect):
    """Follow the optional route in a new profile, including its nested offline document."""
    context = browser.new_context(viewport={"width": 1280, "height": 880})
    page = context.new_page()
    page.set_default_timeout(9500)
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.goto(base)
    page.wait_for_function("navigator.serviceWorker.controller !== null")
    context.set_offline(True)
    need(page.reload().from_service_worker, "四周路线未离线启动")
    expect(page.locator(".path-score")).to_have_text("独立通过 0 / 8")
    for i, task in enumerate(("summarize", "counts", "max_nonempty", "equal_range")):
        page.locator(".path-stop").nth(i).press("Enter")
        page.locator(".path-read").click()
        expect(page.locator(".path-lesson .path-write").first).to_have_text("写 " + task)
        if i != 3:
            page.go_back()
            expect(page.locator(".path-stop").nth(i)).to_have_attribute("aria-pressed", "true")
    page.locator(".path-play").press("Enter")
    frame = page.frame_locator(".path-trace")
    expect(frame.locator("#phase")).to_contain_text("下界")
    frame.locator("#guess-lo").click()
    expect(frame.locator("#feedback")).to_contain_text("再看")
    frame.locator("#guess-hi").click()
    expect(frame.locator("#feedback")).to_contain_text("预测正确")
    line = frame.locator("#source button").nth(6)
    for step in (1, 2, 1):
        line.press("Enter")
        expect(line).to_have_attribute("aria-current", "step")
        expect(frame.locator("#seek")).to_have_value(str(step))
    for target, result in (("2", "[1, 4)"), ("3", "[4, 4)"), ("6", "[5, 5)")):
        frame.locator("#target").fill(target)
        frame.locator("#seek").press("End")
        expect(frame.locator("#phase")).to_contain_text("上界")
        expect(frame.locator("#trace")).to_contain_text(result)
    for width in (320, 390, 768, 1280):
        page.set_viewport_size({"width": width, "height": 860})
        page.wait_for_function("""() => {
            const f = document.querySelector('.path-trace'), el = f.contentDocument.documentElement;
            return el.scrollWidth <= el.clientWidth + 1 && el.scrollHeight <= el.clientHeight + 1 &&
              ['body','main','#prose'].every(q => {
                const e = document.querySelector(q);
                return e.scrollWidth <= e.clientWidth + 1;
              });
        }""")
    page.locator(".path-bottom .path-write").click()
    expect(page.locator('#lab-test')).to_contain_text("336 组")
    expect(page.locator('.lab-tabs [aria-pressed="true"]')).to_have_attribute("data-method", "equal_range")
    page.locator("#lab-test").click()
    expect(page.locator("#lab-result")).to_have_attribute("data-ok", "false")
    page.locator('[data-nav="home"]').click()
    page.locator(".path-stop").last.click()
    expect(page.locator(".path-problem").first).to_contain_text("待重练")
    page.locator(".path-problem").first.click()
    draft = page.locator("#lab-code").input_value()
    page.locator("#lab-test").click()
    page.locator("#lab-coach .coach-action").click()
    page.get_by_role("button", name="推演二分边界").click()
    expect(frame.locator("#phase")).to_contain_text("下界")
    page.locator(".path-lesson .path-write").first.click()
    expect(page.locator("#lab-code")).to_have_value(draft)
    page.locator('[data-nav="home"]').click()
    page.locator(".path-stop").last.click()
    expect(page.locator(".path-problem").first).to_contain_text("用过提示")
    page.locator(".path-retry").click()
    expect(page.locator(".doc-path")).to_have_text("知识体系补全/基础复测.md")
    need(page.evaluate("history.state.fragment") == "w4", "复测题丢失周次")
    need(not page.evaluate("localStorage.length"), "路线不能默认保存个人记录")
    page.goto(base + "four-weeks#w1")
    page.locator("#w4").click()
    expect(page).to_have_url(base + "four-weeks#w4")
    page.reload()
    expect(page.locator("#w4")).to_have_attribute("aria-pressed", "true")
    need(not errors, str(errors))
    context.close()
    print("PASS 四周练习路线、断网推演、边界预测、代码跳步、错题和复测")


def check_window_pause(page, studio, expect):
    page.set_viewport_size({"width": 375, "height": 850})
    studio.locator('.alg-tab[data-topic="window"]').press("Enter")
    seek = studio.locator(".alg-seek")
    pause = studio.locator(".alg-hold input")
    resume = studio.locator(".alg-resume")
    feedback = studio.locator(".alg-feedback")
    play = studio.locator(".alg-play")
    studio.locator(".alg-speed").select_option("2")
    pause.press("Space")
    expect(resume).to_have_text("跳过")
    for step in range(1, 4):
        resume.press("Enter")
        expect(seek).to_have_value(str(step))
    expect(studio.locator(".alg-quiz strong")).to_contain_text("和为 6")
    frozen = studio.locator(".alg-board,.alg-count,.alg-line[aria-current=step]")
    state = frozen.all_text_contents()
    page.wait_for_timeout(1400)  # Two full intervals at 2x.
    need(frozen.all_text_contents() == state, "等待作答时不应更新图、代码或步号")
    studio.locator(".alg-choices button").first.press("Enter")
    expect(feedback).to_contain_text("再想一想")
    expect(resume).to_have_text("继续")
    resume.evaluate("b => { b.click(); b.click(); }")
    expect(studio.locator(".alg-quiz strong")).to_contain_text("和为 8")
    expect(feedback).to_be_empty()
    studio.locator(".alg-choices button").first.press("Enter")
    expect(feedback).to_contain_text("预测正确")
    page.wait_for_timeout(800)
    expect(seek).to_have_value("4")
    seek.press("ArrowLeft")
    expect(feedback).to_be_empty()
    seek.press("End")
    play.press("Enter")
    page.wait_for_timeout(800)
    expect(seek).to_have_value("0")
    pause.press("Space")
    play.press("Enter")
    expect(seek).not_to_have_value("0")
    play.press("Enter")
    seek.press("Home")
    page.set_viewport_size({"width": 1350, "height": 960})


def check_course_diagrams(browser, base, expect):
    """Visit every experiment with the server and browser both offline."""
    context = browser.new_context(viewport={"width": 375, "height": 810})
    page = context.new_page()
    page.set_default_timeout(9500)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(base)
    page.wait_for_function("navigator.serviceWorker.controller !== null", timeout=60000)
    last = {"9020": "A → C ← B", "9021": "两次", "9024": "格 1 ↑ 队首",
            "9311": "计 0", "9331": "107", "9414": "8 降到 7", "9417": "10、2 分",
            "9444": "12 + 12 = 24", "9820": "第六天"}
    with offline_session(page):
        page.evaluate("() => loadDoc('课程实验.md')")
        for code, final_state in last.items():
            path = f"课程实验/COMP{code}.md"
            page.locator(f'#prose a[href$="/COMP{code}.md"]').first.press("Enter")
            expect(page.locator(".doc-path")).to_have_text("知识体系补全/" + path)
            box = page.locator(".comparison")
            diagram = box.locator(".cmp-figure, .cmp-grid")
            step = box.locator(".cmp-timeline button").first
            frames = set()
            for i in range(4):
                if i:
                    step.press("ArrowRight")
                expect(box.locator(".cmp-step")).to_have_text(f"{i + 1} / 4")
                expect(diagram).to_be_visible()
                frames.add(diagram.inner_text())
                need(diagram.evaluate("el => el.scrollWidth <= el.clientWidth + 1"), code + " 图示溢出")
            expect(diagram).to_contain_text(final_state)
            need(len(frames) >= 3, code + " 图示没有响应步骤")
            step.press("Home")
            expect(box.locator(".cmp-step")).to_have_text("1 / 4")
            step.press("End")
            expect(diagram).to_contain_text(final_state)
            box.get_by_text("重置", exact=True).press("Enter")
            expect(box.locator(".cmp-step")).to_have_text("1 / 4")
            page.locator('#prose a[href*="answers/"]').first.press("Enter")
            expect(page.locator(".doc-path")).to_have_text("answers/" + path)
            page.locator("#prose").get_by_text("回到题目", exact=True).first.press("Enter")
            expect(page.locator(".doc-path")).to_have_text("知识体系补全/" + path)
            page.locator("#prose").get_by_text("专题导航", exact=True).first.press("Enter")
            expect(page.locator(".doc-path")).to_have_text("课程实验.md")
        need(not errors, str(errors))
    context.close()
    print("PASS 9 门课程的离线推演、键盘跳步、重置、分离答案与返回")


def check_interval_drill(page, studio, expect):
    page.set_viewport_size({"width": 375, "height": 840})
    snapshot = page.evaluate("JSON.stringify(localStorage)")
    studio.get_by_text("区间混练", exact=True).press("Enter")
    dialog = page.locator(".interval-drill")
    panel = dialog.locator(".interval-panel")
    answers = {"a": ("table", "stable", 6, 1),
               "b": ("move", "positive", 2, 2),
               "c": ("extend", "nonempty", 15, 0)}
    for attempt in range(2):
        seen = []
        for _ in range(3):
            code = panel.get_attribute("data-id")
            seen.append(code)
            method, basis, value, follow = answers[code]
            expect(dialog.locator(".interval-result")).to_have_count(0)
            need(all(word not in dialog.inner_text() for word in ("前缀和", "滑动窗口", "补读", "动态规划")),
                 "混练题面提前显示提示")
            need(dialog.evaluate("el => el.scrollWidth <= el.clientWidth + 1"), "混练溢出")
            submit = dialog.get_by_text("提交判断", exact=True)
            dialog.locator(f'input[value="{method}"]').press("Space")
            expect(submit).to_be_disabled()
            dialog.locator(f'input[value="{basis}"]').press("Space")
            submit.press("Enter")
            expect(dialog.locator(".interval-result")).to_contain_text(f"结果 {value} ·")
            dialog.locator(f'input[name=change][value="{follow}"]').press("Space")
            dialog.get_by_text("核对变式", exact=True).press("Enter")
            expect(dialog).to_contain_text("判断正确")
            dialog.get_by_text("查看回顾" if len(seen) == 3 else "下一题", exact=True).press("Enter")
        need(sorted(seen) == ["a", "b", "c"], "混练题号重复")
        expect(panel.get_by_text("选法（符合）", exact=False)).to_have_count(3)
        expect(panel.get_by_text("依据（符合）", exact=False)).to_have_count(3)
        if not attempt:
            dialog.get_by_text("打乱再练", exact=True).press("Enter")
            need(panel.get_attribute("data-id") != seen[0], "出题顺序未变")
    page.keyboard.press("Escape")
    expect(dialog).to_have_count(0)
    need(page.evaluate("JSON.stringify(localStorage)") == snapshot, "混练不应写成绩")
    page.set_viewport_size({"width": 1350, "height": 960})


def check_algorithm_studio(browser, base, expect):
    """Use the real offline package and a disposable learner profile."""
    context = browser.new_context(viewport={"width": 1350, "height": 960})
    page = context.new_page()
    page.set_default_timeout(9500)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(base)
    page.wait_for_function("navigator.serviceWorker.controller !== null")
    context.set_offline(True)
    need(page.reload().from_service_worker, "算法推演未离线启动")
    page.get_by_role("button", name="查看课程地图", exact=True).click()
    page.locator(".kg-map select").select_option("M02")
    expect(page.locator(".kg-map select")).to_have_value("M02")
    page.locator(".kg-traces button").first.click()
    check_window_pause(page, page.locator(".alg-studio"), expect)
    studio = page.locator(".alg-studio")
    seek = studio.locator(".alg-seek")
    check_interval_drill(page, studio, expect)
    labels = ["window", "list", "tree", "graph", "dp", "prefix", "stack", "backtrack"]
    results = ["2", "[5,4,3,2,1]", "3", "[0,2,4,5]", "2",
               "6", "[4,3,2,1,0]", "[[],[1],[1,2],[1,2,3],[1,3],[2],[2,3],[3]]"]
    for topic, result in zip(labels, results):
        studio.locator(f'.alg-tab[data-topic="{topic}"]').press("Enter")
        expect(studio).to_have_attribute("data-topic", topic)
        expect(studio.locator(".alg-board svg")).to_be_visible()
        graded = topic not in {"prefix", "stack", "backtrack"}
        expect(studio.get_by_role("button", name="写代码", exact=True)).to_have_count(int(graded))
        expect(studio.locator(".alg-line[aria-current=step]")).to_have_count(1)
        studio.locator(".alg-choices button").first.click()
        expect(studio.locator(".alg-feedback")).not_to_be_empty()
        seek.press("End")
        expect(studio.locator(".alg-result strong")).to_have_text(result)
        seek.press("ArrowLeft")
        expect(studio.locator(".alg-result")).to_be_hidden()
        seek.press("Home")
        # The lesson link and independent task both lead to real cached Markdown.
        studio.locator(".alg-title").get_by_text("读讲义", exact=True).click()
        expect(page.locator(".doc-path")).to_have_text(f"知识体系补全/算法推演/{topic}.md")
        expect(page.locator("#editor")).to_have_count(int(graded))
        page.locator(".alg-launch").first.click()
        studio.locator(".alg-title").get_by_text("独立题", exact=True).click()
        expect(page.locator("#prose #practice")).to_have_count(1)
        need(page.evaluate("history.state.fragment") == "practice", "独立题锚点错误")
        page.locator('#prose a[href*="answers/"]').first.click()
        expect(page.locator(".doc-path")).to_have_text(f"answers/算法推演/{topic}.md")
        page.get_by_role("button", name="回到推演", exact=True).click()
        expect(studio).to_have_attribute("data-topic", topic)

    studio.locator('[data-topic="list"]').click()
    line = studio.locator('[data-line="5"]')
    for expected in (2, 5, 8, 11, 14, 2):
        line.press("Enter")
        expect(seek).to_have_value(str(expected))
        expect(line).to_have_attribute("aria-current", "step")
    studio.locator(".alg-edit").click()
    field = studio.locator(".alg-data input").first
    field.fill("4,,5")
    field.press("Enter")
    expect(studio.locator(".alg-error")).to_contain_text("空项")
    expect(seek).to_have_value("2")
    field.fill("-1,7,7")
    field.press("Enter")
    expect(studio.locator(".alg-error")).to_be_empty()
    seek.press("End")
    expect(studio.locator(".alg-result strong")).to_have_text("[7,7,-1]")
    studio.locator(".alg-title").get_by_text("读讲义", exact=True).click()
    page.go_back()
    expect(studio.locator(".alg-result strong")).to_have_text("[7,7,-1]")
    seek.press("Home")
    studio.locator(".alg-speed").select_option("2")
    studio.locator(".alg-play").click()
    expect(seek).not_to_have_value("0")
    studio.locator('[data-topic="graph"]').click()
    expect(studio.locator(".alg-play")).to_have_text("播放")
    for width in (320, 390, 768, 1280):
        page.set_viewport_size({"width": width, "height": 865})
        for topic in labels:
            studio.locator(f'.alg-tab[data-topic="{topic}"]').press("Enter")
            page.evaluate("() => document.fonts.ready.then(() => new Promise(requestAnimationFrame))")
            need(page.evaluate("""() => ['body','main','.alg-studio','.alg-board','.alg-source'].every(q=>{
                const e=document.querySelector(q); return e.scrollWidth<=e.clientWidth+1;
            })"""), f"{topic} 推演在 {width}px 溢出")
        if width == 320:
            studio.locator('[data-topic="graph"]').click()
            studio.locator(".alg-picker").select_option("3")
            seek.press("End")
            expect(studio.locator(".alg-result strong")).to_have_text("[0]")
            studio.locator(".alg-edit").click()
            expect(studio.locator(".alg-data input")).to_have_count(4)
            studio.locator(".alg-edit").click()
    need(not page.evaluate("localStorage.length"), "推演不应默认保存进度或自定义输入")

    page.set_viewport_size({"width": 375, "height": 820})
    studio.locator('.alg-tab[data-topic="list"]').press("Enter")
    studio.locator(".alg-title").get_by_text("读讲义", exact=True).press("Enter")
    page.get_by_role("button", name="10 分钟", exact=True).press("Enter")
    expect(page.locator(".doc-nav select")).to_have_value("画出第一步")
    page.locator("#prose a").filter(has_text="核对重复值").last.press("Enter")
    expect(page.locator(".doc-nav select")).to_have_value("核对重复值")
    page.locator("#bookmark").press("Enter")
    page.locator("#save-place").press("Enter")
    page.reload()
    page.locator("#prose h1").wait_for()
    page.locator("#bookmark").press("Enter")
    page.locator("#saved-place button").first.press("Enter")
    expect(page.locator(".doc-nav select")).to_have_value("核对重复值")
    page.get_by_role("button", name="推演重复值").press("Enter")
    expect(studio.locator(".alg-summary")).to_contain_text("4,4,2,4")
    seek.press("End")
    page.go_back()
    page.get_by_role("button", name="45 分钟", exact=True).press("Enter")
    expect(page.locator(".doc-nav select")).to_have_value("独立题")
    page.locator('#prose a[href*="answers/"]').first.press("Enter")
    expect(page.locator(".doc-path")).to_have_text("answers/算法推演/list.md")
    need(page.evaluate("Object.keys(localStorage)") == ["reading-library/section/v1"], "只应写入书签")
    need(not errors, str(errors))
    context.close()
    print("PASS 知识地图到八类推演、改参、跳行、播放、回退、独立题和单独答案，离线及窄屏")


def test_browser(browser, base, expect):
    context = browser.new_context(viewport={"width": 1280, "height": 830})
    context.set_default_timeout(30000)
    errors = []
    context.on("page", lambda p: p.on("pageerror", lambda e: errors.append(str(e))))
    requests = []
    context.on("request", lambda req: requests.append((req.method, req.url)))
    page = context.new_page()
    page.goto(base)
    page.wait_for_function("navigator.serviceWorker.controller !== null")
    page.reload()
    page.locator("#prose h1").wait_for()
    need(page.evaluate("""async () => {
      const manifest = await (await fetch(document.querySelector('link[rel=manifest]').href)).json();
      if (manifest.name !== 'LearnAtlas · 知途' || manifest.short_name !== 'LearnAtlas') return false;
      if (manifest.id !== '/' || manifest.scope !== '/') return false;
      if (manifest.display !== 'standalone' || manifest.start_url !== '/') return false;
      for (const size of [192,512]) {
        const icon = manifest.icons.find(i => i.sizes === size + 'x' + size);
        const image = await createImageBitmap(await (await fetch(icon.src)).blob());
        if (image.width !== size || image.height !== size) return false;
      }
      return true;
    }"""), "安装信息或图标有误")
    coach(page, expect)
    saved = "keys => keys.map(k => localStorage.getItem(k))"
    records = page.evaluate(saved, SAVED)
    need(all(records) and "W1.peak" in records[2], "缺书签、草稿或错题记录")
    need(page.evaluate("""async () => {
      const cache = await caches.open((await caches.keys())[0]);
      return (await cache.keys()).every(r => !r.url.includes('?') && !r.url.includes('api/plan')) &&
        !(await (await cache.match('/offline-pack')).json()).plan.rows.some(r => r.review);
    }"""), "离线包不应缓存私人路线和查询")

    Server.offline = True
    context.set_offline(True)
    other = context.new_page()
    response = other.goto(base)
    need(response.from_service_worker, "未从离线缓存打开")
    other.locator(".today .resume").click()
    expect(other.locator(".doc-path")).to_have_text(WEEK)
    week(other, expect)
    other.evaluate("() => loadDoc(workshopIndex)")
    other.get_by_label("筛选工程实战").fill("A01")
    other.locator(".workshop-table a:visible").click()
    expect(other.locator("#prose .expected-output").first).to_be_visible()
    other.locator('#prose a[href*="answers/"][href$="A01.md"]').click()
    expect(other.locator(".doc-path")).to_have_text("answers/工程实战/A01.md")
    check_layout(other, expect)
    other.evaluate("() => loadDoc('知识体系补全/工程实战/A02.md')")
    other.locator(".workshop-experiment summary").click()
    other.get_by_label("第一块字节数").press("End")
    expect(other.locator(".model-result")).to_contain_text("先输出「A课」")
    check_layout(other, expect)
    other.evaluate("() => loadDoc('topics/概率与统计/显著性检验与多重比较.md')")
    other.locator(".katex-display").first.wait_for()
    check_layout(other, expect)
    other.locator("[data-nav=home]").click()
    other.locator(".today .primary").first.click()
    options = other.locator(".prediction button")
    options.nth(1).press("Enter")
    expect(other.locator("details[open] summary").first).to_contain_text("收起解释")
    check_layout(other, expect)
    other.locator("[data-nav=insights]").click()
    expect(other.locator(".insight-warning")).to_contain_text("无法读取终端成绩")
    other.locator(".insights input[type=number]").fill("25")
    other.locator(".insights form button").click()
    expect(other.locator(".insight-totals")).to_contain_text("25 分钟")
    other.locator("[data-nav=lab]").click()
    expect(other.locator("#lab-code")).to_have_value("def first_peak(raw):\n    return 0")
    need(other.evaluate(saved, SAVED) == records, "离线重开应保留原有记录")
    other.locator("#lab-code").press("Control+Enter")
    expect(other.locator("#lab-result")).to_contain_text("找不到函数")
    records = other.evaluate(saved, SAVED)
    need('"W1"' in records[2] and "W1.peak" in records[2], "应同时保留原有错题和断网后新增的错题")
    Server.offline = False
    Server.upgrade = True
    context.set_offline(False)
    with context.expect_event("serviceworker") as installed:
        other.evaluate("async () => { await (await navigator.serviceWorker.ready).update(); }")
    replacement = installed.value
    other.wait_for_function("async () => Boolean((await navigator.serviceWorker.ready).waiting)")
    expect(other.locator("#offline-status")).to_contain_text("新版已就绪")
    expect(other.locator("#offline-info")).to_have_text("离线与安装")
    expect(other.locator("#offline-status")).to_contain_text("先保存或下载")
    expect(other.locator("#offline-status + p")).to_contain_text("当前课程版本")
    need(other.evaluate(saved, SAVED) == records, "等待更新期间丢失作答")
    latest = context.new_page()
    page.close()
    other.close()
    # The last controlled page releases the old worker asynchronously. Wait for
    # the browser to finish the new activation before opening an offline client.
    need(replacement.evaluate("""async () => {
      const until = Date.now() + 15000;
      while (Date.now() < until) {
        if (!self.registration.waiting && self.registration.active?.state === 'activated')
          return RELEASE.startsWith('upgrade-');
        await new Promise(resolve => setTimeout(resolve, 50));
      }
      return false;
    }"""), "关闭旧页面后未激活新版")
    context.set_offline(True)
    latest.goto(base, wait_until="domcontentloaded")
    latest.wait_for_function("""async () => {
      const names = (await caches.keys()).filter(x => x.startsWith('reading-library-course-'));
      return names.length === 1 && names[0].includes('upgrade-');
    }""")
    latest.reload()
    latest.locator(".today .resume").wait_for()
    need(latest.evaluate(saved, SAVED) == records, "版本更新覆盖草稿、错题或书签")
    need(all(method == "GET" and url.startswith(base) for method, url in requests), "存在外发请求")
    need(not errors, str(errors))
    context.close()

    # A missing coach must not disable the editor or grading.
    context = browser.new_context(service_workers="block")
    page = context.new_page()
    page.route("**/coach.js", lambda route: route.fulfill(content_type="text/javascript", body=""))
    page.goto(base)
    page.locator(".home-lab").click()
    page.locator("#lab-test").click()
    expect(page.locator("#lab-result")).to_have_attribute("data-ok", "false")
    expect(page.locator("#lab-coach")).to_be_empty()
    context.close()


def check_search_index():
    from reader_offline import search_sections
    docs = {
        "keep.md": ("# 同名课程\n## 旧节\n## 旧节\n<details>\n## 私下作答\n</details>\n"
                    "```python\n# 示例注释\n```\n## 参考答案\n### 隐藏讲解\n"),
        "gone.md": "# 旧课\n## 旧节\n",
        "answers/test.md": "# 不得出现\n",
    }
    original = search_sections(docs)
    need(original == [["gone.md", "旧课", [["旧节", "旧节"]]],
                      ["keep.md", "同名课程", [["旧节", "旧节"]]]], "折叠内容、重复标题或代码进入索引")
    del docs["gone.md"]
    docs["keep.md"] = "# 同名课程\n## 新节\n"
    docs["new.md"] = "# 新课\n"
    need(search_sections(docs) == [["keep.md", "同名课程", [["新节", "新节"]]],
                                  ["new.md", "新课", []]], "更新后仍有旧课程")


def check_offline_search(browser, base, expect):
    check_search_index()
    context = browser.new_context(viewport={"width": 375, "height": 820})
    setup = context.new_page()
    setup.goto(base)
    setup.wait_for_function("!!navigator.serviceWorker.controller", timeout=60000)
    setup.close()
    with patch.object(Server, "offline", True):
        context.set_offline(True)
        page = context.new_page()
        page.set_default_timeout(10000)
        need(page.goto(base).from_service_worker, "重开时未使用离线包")
        page.locator("button.find").press("Enter")
        field = page.locator("#q")
        box = page.locator("#search-results")

        def search(text):
            field.fill(text)
            field.press("Enter")
            expect(box).to_contain_text("离线 · 只查课程编号")

        search("没有这一节xyz")
        expect(box).to_contain_text("没有结果")
        search("M02")
        box.get_by_role("button", name="打开 M02 ·", exact=False).first.press("Enter")
        expect(page.locator(".doc-path")).to_contain_text("30模块核心路线.md")
        page.go_back()
        expect(field).to_have_value("M02")
        search("滑动窗口")
        window = box.get_by_role("button", name="打开 滑动窗口 · 最短要读几天")
        expect(window).to_have_count(1)
        window.press("Enter")
        expect(page.locator(".doc-path")).to_have_text("知识体系补全/算法推演/window.md")
        page.go_back()
        expect(window).to_be_focused()
        search("为什么不用回头")
        section = box.get_by_role("button", name="打开 为什么不用回头", exact=True)
        expect(section).to_have_count(1)
        need(box.evaluate("el => el.scrollWidth <= el.clientWidth + 1"), "小节搜索结果溢出")
        section.press("Enter")
        expect(page.locator(".doc-nav select")).to_have_value("为什么不用回头")
        page.go_back()
        expect(field).to_have_value("为什么不用回头")
        expect(section).to_be_focused()
        page.locator("#scope").select_option("answers")
        expect(box).to_contain_text("此范围需要本机服务")
        box.get_by_text("改查离线课程目录").press("Enter")
        expect(section).to_be_visible()
        need(page.evaluate("""async () => {
          const keys = await (await caches.open((await caches.keys()).find(k =>
            k.startsWith("reading-library-course-")))).keys();
          return !keys.some(k => k.url.includes("/api/search"));
        }"""), "不应缓存查询")
    context.set_offline(False)
    field.fill("滑动窗口")
    field.press("Enter")
    expect(box.locator(".hit-snippet").first).to_be_attached()
    expect(box).not_to_contain_text("离线 · 只查课程编号")
    field.fill("Moffat")
    page.locator("#scope").select_option("books_short")
    expect(box.locator(".hit-snippet").first).to_be_attached()
    box.locator(".hit button").first.press("Enter")
    expect(page.locator(".doc-path")).to_contain_text("books/")
    expect(page.locator("#prose")).to_contain_text("Moffat")
    context.close()

    # An older cache has readable pages and routes but no heading index.
    old_pack = reader.reader_offline.course_pack(reader.build_tree(), reader.course_file)
    del old_pack["sections"]
    with patch.object(reader.reader_offline, "course_pack", return_value=old_pack):
        legacy = browser.new_context()
        page = legacy.new_page()
        page.goto(base)
        page.wait_for_function("!!navigator.serviceWorker.controller", timeout=60000)
        with offline_session(page):
            page.locator("button.find").press("Enter")
            page.locator("#q").fill("M02")
            page.locator("#q").press("Enter")
            page.get_by_text("打开课程地图", exact=True).press("Enter")
            expect(page.locator(".kg-map select")).to_have_value("M02")
        legacy.close()
    print("PASS 离线重开、课程和小节搜索、返回、范围及服务恢复")


def check_update_now(browser, base, expect):
    Server.upgrade = False
    context = browser.new_context(viewport={"width": 1280, "height": 800})
    page = context.new_page()
    page.goto(base)
    page.wait_for_function("!!navigator.serviceWorker.controller")
    page.evaluate("localStorage.setItem('update-test', 'kept')")
    other = context.new_page()
    other.goto(base)
    other.locator(".home-lab").click()
    other.locator("#lab-code").fill("print('unfinished')")
    page.locator("#offline-info").click()
    status = page.locator("#offline-status")
    check = page.get_by_role("button", name="检查更新")
    active = page.locator("#offline-status + p")
    expect(active).to_contain_text("当前课程版本")
    original = active.text_content()
    # The isolated test container has loopback but no external interface.
    # Verify the live origin, independently of the OS connectivity hint.
    check.click()
    expect(status).to_contain_text("版本一致", timeout=30000)
    # The cached shell is available even if the local process has stopped.
    with patch.object(Server, "offline", True):
        check.click()
        expect(status).to_contain_text("联系不上阅读器")
        expect(status).to_contain_text(base.rstrip("/"))
        expect(status).to_contain_text(f"python reader.py --port {urlsplit(base).port}")
        expect(check).to_be_enabled()
        expect(active).to_have_text(original)
    with patch.object(Server, "wrong_service", True):
        check.click()
        expect(status).to_contain_text("未识别到阅读器")
    check.click()
    expect(status).to_contain_text("版本一致", timeout=30000)
    Server.upgrade = True
    with patch.object(Server, "broken_pack", True):
        check.click()
        expect(status).to_contain_text("下载未完成", timeout=30000)
        expect(active).to_have_text(original)
        expect(check).to_be_enabled()
        expect(other.locator("#lab-code")).to_have_value("print('unfinished')")
    check.click()
    apply = page.get_by_role("button", name="立即更新")
    expect(apply).to_be_visible(timeout=30000)
    expect(active).to_have_text(original)
    expect(page.locator("#offline-pending")).to_contain_text("upgrade-")
    page.once("dialog", lambda dialog: dialog.dismiss())
    apply.click()
    expect(apply).to_be_enabled()
    need(page.evaluate("async () => !!(await navigator.serviceWorker.ready).waiting"), "取消却启用了新版")
    page.once("dialog", lambda dialog: dialog.accept())
    with page.expect_navigation(wait_until="domcontentloaded"):
        apply.click()
    expect(page.locator("#offline-status + p")).to_contain_text("upgrade-")
    need(page.evaluate("localStorage.getItem('update-test')") == "kept", "更新丢失已保存记录")
    expect(other.locator("#lab-code")).to_have_value("print('unfinished')")
    other.locator("#offline-info").click()
    expect(other.get_by_role("button", name="刷新此页")).to_be_visible()
    context.close()
    print("PASS 原端口断连与重试、误接其他服务、下载失败、确认更新和跨窗口草稿保护")


def check_localhost(browser, port):
    ip = f"http://127.0.0.1:{port}"
    local = f"http://localhost:{port}"
    page = browser.new_page()
    for path in ["/", "/?q=a%20b&n=1#part", "/four-weeks#w2"]:
        response = page.goto(ip + path)
        need(page.url == local + path and response.ok, "地址、端口或片段丢失 " + path)
    page.context.close()


def main():
    from playwright.sync_api import expect, sync_playwright
    assets = reader_assets.load(KB.parent / ".reader-cache")
    need(assets, "请先运行 python3 reader.py --prepare-offline")
    with TemporaryDirectory() as tmp, patch.object(study, "LOG", Path(tmp) / "test.jsonl"), \
            patch.object(Server, "vendor", assets), ThreadingHTTPServer(("127.0.0.1", 0), Server) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            with sync_playwright() as driver:
                browser = driver.chromium.launch(executable_path=shutil.which("chromium"))
                check_localhost(browser, server.server_port)
                check_offline_search(browser, f"http://localhost:{server.server_port}/", expect)
                check_course_diagrams(browser, f"http://localhost:{server.server_port}/", expect)
                check_algorithm_studio(browser, f"http://localhost:{server.server_port}/", expect)
                check_practice_path(browser, f"http://localhost:{server.server_port}/", expect)
                check_local_places(browser, f"http://localhost:{server.server_port}/", expect)
                test_browser(browser, f"http://localhost:{server.server_port}/", expect)
                check_update_now(browser, f"http://localhost:{server.server_port}/", expect)
                print("PASS Chromium", browser.version, "两种错因、停用辅导、窄屏、断网重开、升级保留三类记录")
                browser.close()
                need(not study.LOG.exists(), "不应写入个人学习记录")
        finally:
            server.shutdown()
            worker.join()


if __name__ == "__main__":
    main()
