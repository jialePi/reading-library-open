"""Run the in-lesson workflow with real offline workers and an empty learner profile."""
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from http.server import ThreadingHTTPServer
from unittest.mock import patch
import re
import shutil

from check_offline_reader import Server, offline_session, reader, reader_assets, study
from project_checks import KB, need


def check_editor(browser, base, expect):
    context = browser.new_context(viewport={"width": 1280, "height": 900})
    page = context.new_page()
    page.set_default_timeout(9000)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(base)
    with offline_session(page):
        exercise(page, expect)
    need(not errors, str(errors))
    context.close()


def exercise(page, expect):
    page.wait_for_selector(".trace-entry")
    page.evaluate("""() => {
      window.events = [];
      const mark = learningGuide.algorithm;
      learningGuide.algorithm = (id,state) => {events.push([id,state]); mark(id,state)};
      addEventListener("lab-attempt", e => events.push(e.detail));
    }""")
    editor = page.locator("#editor textarea")
    output = page.locator(".ll-output")
    page.locator(".trace-entry").click()
    page.locator(".alg-title").get_by_text("写代码", exact=True).click()
    expect(editor).to_be_visible()
    need(page.evaluate("events") == [], "浏览不应产生练习记录")
    wrong = "def shortest(a, target):\n    total = 0\n    for i, x in enumerate(a):\n        total += x\n        if total >= target:\n            return i + 1\n    return 0"
    editor.fill(wrong)
    page.locator(".ll-presets button").last.click()
    editor.press("Control+Enter")
    expect(output).to_contain_text("当前示例通过")
    need(page.evaluate("events.length") == 0, "单例不得评分")
    page.locator(".ll-test").click()
    expect(output).to_contain_text("第 1 组未通过")
    need(page.evaluate("events") == [["window", "helped"], ["window", "retry"]], "未登记错题")
    expect(page.locator(".ll-diff dd").nth(1)).to_have_text("2")
    expect(page.locator(".ll-diff dd").last).to_have_text("4")
    page.locator(".ll-retry").click()
    expect(page.locator(".ll-form input").first).to_have_value("2,3,1,2,4,3")
    page.locator(".ll-replay input").press("End")
    expect(page.locator(".ll-line")).to_contain_text("return i + 1")
    expect(page.locator(".ll-locals")).to_contain_text("total = 8")
    page.locator(".ll-line").click()
    need(editor.evaluate("e=>e.value.slice(e.selectionStart,e.selectionEnd).trim()") == "return i + 1",
         "未定位到学生执行行")
    page.locator(".ll-gap").click()
    expect(page.locator(".doc-path")).to_have_text("知识体系补全/从错例补读.md")
    expect(page.locator("#window")).to_have_count(1)
    page.locator('#prose a[href*="answers/"][href$="#window"]').click()
    expect(page.locator(".doc-path")).to_have_text("answers/从错例补读.md")
    page.go_back()
    page.go_back()
    expect(editor).to_have_value(wrong)
    page.locator(".ll-reference").click()
    expect(page.locator(".alg-data input").first).to_have_value("2,3,1,2,4,3")
    page.locator(".alg-title").get_by_text("回去写代码").click()
    expect(editor).to_have_value(wrong)
    editor.fill("def shortest(a, target):\n    print('<b>hi</b>')\n    return 5")
    page.locator(".ll-run").click()
    expect(page.locator(".ll-print")).to_contain_text("<b>hi</b>")
    expect(output.locator("b")).to_have_count(0)
    editor.fill("def shortest(a, target):\n    while True:\n        pass")
    page.locator(".ll-run").click()
    expect(page.locator(".ll-replay")).to_contain_text("中间步骤已省略")
    editor.fill("def shortest(a, target):\n    return 1")
    expect(output).to_be_empty()
    page.evaluate("""() => {
      window.WorkerCopy = Worker;
      Worker = class { constructor() { throw Error("unsupported") } };
      document.querySelector(".ll-test").click();
    }""")
    expect(output).to_contain_text("本次未判定")
    page.evaluate("() => { Worker = window.WorkerCopy; }")
    need(page.evaluate("events.filter(e=>e[1]==='retry').length") == 1, "不可用误记为失败")

    # Grade the very functions presented in the lecture and in its separate answer.
    models = page.evaluate("""algorithmModels
        .filter(({id})=>lessonLab.title(id) && lessonLab.title(id+"_extra"))
        .map(({id,code})=>({id,code}))""")
    need([item["id"] for item in models] == ["window", "list", "tree", "graph", "dp"],
         "核对讲义编辑器的五对已登记练习")
    for model in models:
        topic = model["id"]
        page.evaluate("id=>lessonLab.open(id)", topic)
        source = (KB / "answers/算法推演" / (topic+".md")).read_text(encoding="utf-8")
        extra = re.search(r"^def [\s\S]*?\n\n", source, re.M).group()
        if topic == "graph":
            extra = "from collections import deque\n" + extra
        for task, code in [(topic, "\n".join(model["code"])), (topic+"_extra", extra)]:
            page.locator(f'.ll-tabs [data-task="{task}"]').click()
            if task == "list_extra":
                editor.fill("def reverse_prefix(head, k):\n    return head")
                page.locator(".ll-test").click()
                expect(page.locator(".ll-replay")).to_be_visible()
                page.locator(".ll-reference").click()
                page.locator(".alg-title").get_by_text("回去写代码").click()
                expect(page.locator('.ll-tabs [aria-pressed="true"]')).to_have_attribute("data-task", task)
                need("return head" in editor.input_value(), "变式错题返回后丢失草稿")
            editor.fill(code)
            page.locator(".ll-test").click()
            expect(output).to_contain_text("组全部通过")
            need(page.evaluate("events.at(-1)") == [task,"solo"], "未交给推荐层核算求助和首答")
            page.set_viewport_size({"width": 320, "height": 750})
            need(page.evaluate("""['main','body','#editor'].every(s=>{
              const el=document.querySelector(s);return el.scrollWidth <= el.clientWidth+1;
            })"""), task+" 编辑器超出屏幕")
            page.set_viewport_size({"width": 1280, "height": 900})
    need(page.evaluate("events.every(Array.isArray)"), "算法练习不得误记到旧错题本")

    weeks = [
        ("Python 与数据科学/从输入到可验证的小程序", "summarize", "first_peak"),
        ("数据结构与算法基础/未下载教材学习单-复杂度与摊还分析", "counts", "snapshot"),
        ("竞赛算法与刷题/约束估算与暴力对照", "max_nonempty", "brute_nonempty"),
        ("数据结构与算法基础/二分边界与重复元素", "equal_range", "batch"),
    ]
    for doc, a, b in weeks:
        page.evaluate("path=>loadDoc(path,false,'editor')", "topics/"+doc+".md")
        for task in [a,b]:
            page.locator(f'.ll-tabs [data-task="{task}"]').click()
            source = editor.input_value()
            need(source.count("def ") == 1 and "def "+task+"(" in source, task+" 模板错误")
            page.locator(".ll-test").click()
            expect(page.locator(".ll-replay")).to_be_visible()
            detail = page.evaluate("events.at(-1)")
            need(set(detail) == {"mode","task","reason","passed"} and detail["task"] == task and
                 detail["mode"] == "test" and not detail["passed"], task+" 讲义自测事件泄漏或错误")
    # The student and reference playbacks share data, never source or query strings.
    for task, sample, raw, key in [
        ("summarize", "05, 3", "05, 3", ""),
        ("counts", "5", "5", ""),
        ("max_nonempty", "[-4, -1]", "-4,-1", ""),
        ("equal_range", "[1, 2, 2, 5], 2", "1,2,2,5", "2"),
    ]:
        entry = next(row for row in weeks if task in row)
        page.evaluate("path=>loadDoc(path,false,'editor')", "topics/"+entry[0]+".md")
        page.locator(f'.ll-tabs [data-task="{task}"]').click()
        # Use a well-formed incorrect answer so the contract is the only failure.
        sig = page.locator(".ll-signature").text_content()
        editor.fill("def "+sig+":\n    return -7")
        page.locator(".ll-form input").fill(sample)
        page.locator(".ll-run").click()
        page.locator(".ll-output .path-compare").click()
        frame = page.frame_locator(".ll-output iframe")
        expect(frame.locator("#data")).to_have_value(raw)
        expect(frame.locator("#target")).to_have_value(key)
        expect(frame.locator("#problem")).to_be_hidden()
        expect(page.locator(".ll-output iframe")).to_have_attribute("src", "/four-weeks#w"+str(weeks.index(entry)+1))
        if task == "equal_range":
            frame.locator("#seek").press("End")
            expect(frame.locator("#trace")).to_contain_text("3")
            page.locator(".ll-form input").fill("[10000], 10000")
            page.locator(".ll-run").click()
            expect(output.locator(".ll-replay")).to_be_visible()
            expect(output.locator(".path-compare")).to_have_count(0)
    page.evaluate("switchTab('lab',true,'summarize')")
    page.locator("#lab-test").click()
    expect(page.locator("#lab-result .ll-replay")).to_be_visible()
    need("trace" not in page.evaluate("events.at(-1)"), "执行帧被外发")
    # Navigation cancels both workers before a slow document response arrives.
    page.evaluate("""() => {
      events.length=0;
      document.querySelector('#lab-test').click();
      return lessonLab.open('tree');
    }""")
    page.evaluate("""() => {
      document.querySelector('.ll-test').click();
      return loadDoc('README.md');
    }""")
    page.wait_for_selector(".trace-entry")
    need(page.evaluate("!events.length && !localStorage.length"), "残留判题或默认保存了私人输入")
    print("PASS 离线讲义内判题 10 + 8，反例回放、定位、重试、补读、变式返回、320px、取消和事件边界")


def main():
    from playwright.sync_api import sync_playwright, expect
    assets = reader_assets.load(KB.parent / ".reader-cache")
    need(assets, "请先运行 python3 reader.py --prepare-offline")
    with TemporaryDirectory() as tmp, patch.object(study, "LOG", Path(tmp)/"empty.jsonl"), \
            patch.object(reader, "DB_PATH", Path(tmp)/"empty.db"), patch.object(Server, "vendor", assets), \
            ThreadingHTTPServer(("127.0.0.1", 0), Server) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
                check_editor(browser, f"http://localhost:{server.server_port}/", expect)
                browser.close()
                need(not study.LOG.exists(), "练习不应自动写学习日志")
        finally:
            server.shutdown()
            worker.join()


if __name__ == "__main__":
    main()
