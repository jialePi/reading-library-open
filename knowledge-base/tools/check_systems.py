"""Cross-check the three systems lessons and exercise them in the offline reader."""
from http.server import ThreadingHTTPServer
from itertools import permutations, product
import json
from pathlib import Path
import random
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from unittest.mock import patch

from project_checks import KB, need
from check_offline_reader import Server, offline_session

sys.path.insert(0, str(KB.parent))
import reader
import reader_assets
import study

LESSONS = {
    "os": ("M13", "时间片轮转", "进程隔离与调度时间", "([0, 2, 4], [10, 4, 6])"),
    "net": ("M15", "TCP 累计确认", "序号确认与滑动窗口", "[(103, 0), (103, 2), (108, 0)]"),
    "db": ("M16", "事务写偏差", "事务隔离与写偏差", "4"),
}


def check_lessons():
    for topic, (_, _, _, expected) in LESSONS.items():
        path = KB / "知识体系补全" / "系统推演" / (topic + ".md")
        code, = re.findall(r"```python\n(.*?)\n```", path.read_text(encoding="utf8"), flags=re.S)
        output = subprocess.check_output([sys.executable, "-IB", "-c", code], text=True, timeout=5)
        need(output.strip() == expected, f"{topic} 讲义示例结果不符")


def check_cpu(raw, run):
    # Independent oracle: visit unfinished jobs by round number, without a queue.
    jobs = list(map(int, raw[0].replace("，", ",").split(",")))
    q = int(raw[1])
    left = jobs[:]
    first = [None] * len(jobs)
    finish = first[:]
    tape = []
    t = 0
    for start in range(0, max(jobs), q):
        for i, burst in enumerate(jobs):
            if burst <= start:
                continue
            if first[i] is None:
                first[i] = t
            frame = run["frames"][len(tape)]
            end = t + min(q, burst - start)
            need(frame["queue"][0] == "ABCDE"[i] and frame["time"] == t, raw)
            need(frame["quiz"]["answer"] == str(end), raw)
            tape.append({"job": "ABCDE"[i], "start": t, "end": end})
            left[i] -= end - t
            t = end
            if not left[i]:
                finish[i] = t
            after = run["frames"][len(tape)]
            need([row["left"] for row in after["rows"]] == left, raw)
            need(after["time"] + sum(left) == sum(jobs), raw)
    need(run["frames"][-1]["tape"] == tape and not run["frames"][-1]["queue"], raw)
    need(run["result"] == {"first": first, "finish": finish}, raw)


def check_net(raw, run):
    base = int(raw[0])
    seen = set()
    for i, segment in enumerate(raw[1].replace("，", ",").split(",")):
        left, length = map(int, segment.split("+"))
        seen.update(range(left, left + length))
        ack = min(set(range(base, base + 25)) - seen)
        before, after = run["frames"][i:i + 2]
        need(before["quiz"]["answer"] == str(ack), raw)
        need(after["ack"] == ack == run["result"][i], raw)
        need(set(after["received"]) == seen and after["pending"] == sum(b > ack for b in seen), raw)


def check_db(raw, run):
    order, policy = raw
    first, second = sorted("AB", key=order.rindex)
    skew = order[0] != order[1] and policy == "snapshot"
    need(run["result"] == ([] if skew else [second]), raw)
    need([f["count"] for f in run["frames"]] ==
         [2 - (i > order.rindex(first)) - (i == 4 and skew) for i in range(5)], raw)
    for i, actor in enumerate(order):
        other = "B" if actor == "A" else "A"
        if i == order.index(actor):
            answer = "在岗" if i < order.rindex(other) else "已离岗"
        else:
            answer = "能" if actor == first or skew else "不能"
        need(run["frames"][i]["quiz"]["answer"] == answer, raw)


def check_models():
    cases = [("os", [",".join(jobs), str(q)])
             for n in range(1, 5) for jobs in product("124", repeat=n) for q in (1, 2, 3, 12)]
    cases.extend([("os", ["12，12，12，12，12", "1"]), ("os", ["4,1,5", "3"]),
                  ("net", ["200", "202+4,201+3,200+1,203+5,202+4"]), ("net", ["9999", "9999+24"])])
    rng = random.Random(16)
    for _ in range(120):
        base = rng.randint(0, 9999)
        parts = []
        for _ in range(rng.randint(1, 12)):
            start = rng.randrange(24)
            parts.append(f"{base + start}+{rng.randint(1, 24 - start)}")
        cases.append(("net", [str(base), ",".join(parts)]))
    cases.extend(("db", ["".join(order), policy])
                 for order in sorted(set(permutations("AABB"))) for policy in ("snapshot", "guard"))
    invalid = [
        ("os", ["1,,2", "1"]), ("os", ["1,1,1,1,1,1", "2"]), ("os", ["-1", "2"]),
        ("os", ["1", "0"]), ("os", ["13", "1"]), ("os", ["1", "1.5"]),
        ("net", ["0", "1+24"]), ("net", ["0", "24+1"]), ("net", ["1", "0+1"]),
        ("net", ["0", "0+0"]), ("net", ["0", "1"]), ("net", ["0", "0+1," * 12 + "0+1"]),
        ("db", ["AB", "guard"]), ("db", ["AAAB", "guard"]), ("db", ["ABAB", "bogus"]),
    ]
    script = """
      require('./web/systems.js');
      const {models}=systemStudio;
      const run=([id,args])=>models.find(m=>m.id===id).run(args);
      const [cases,invalid]=JSON.parse(require('fs').readFileSync(0,'utf8'));
      for (const m of models) for (const [, ...args] of m.presets) cases.push([m.id,args]);
      for (const item of invalid) {
        try {run(item);} catch (e) {if (e.constructor===Error && e.message) continue; throw e;}
        throw Error(JSON.stringify(item));
      }
      console.log(JSON.stringify(cases.map(c=>[...c,run(c)])));
    """
    output = subprocess.check_output(["node", "-e", script], text=True, cwd=KB.parent, timeout=20,
                                     input=json.dumps([cases, invalid]))
    results = json.loads(output)
    for topic, args, run in results:
        for frame in run["frames"][:-1]:
            quiz = frame["quiz"]
            need(len(set(quiz["choices"])) >= 2 and quiz["answer"] in quiz["choices"], args)
        need("quiz" not in run["frames"][-1], args)
        {"os": check_cpu, "net": check_net, "db": check_db}[topic](args, run)
    print(f"PASS 三份可运行讲义、{len(results)} 组逐步对照和 {len(invalid)} 组无效输入")


def check_reader(page, expect):
    studio = page.locator(".sys-page")
    seek = studio.get_by_role("slider", name="推演进度")
    page.locator("[data-nav=systems]").press("Enter")
    expect(studio.locator("h1")).to_have_text(LESSONS["os"][1])
    for i, (topic, (unit, title, origin, _)) in enumerate(LESSONS.items()):
        tab = studio.locator(f'.alg-tab[data-topic="{topic}"]')
        tab.press("Enter")
        expect(tab).to_be_focused()
        expect(studio.locator("h1")).to_have_text(title)
        choices = studio.locator(".alg-choices button")
        correct = ("2", "103", "在岗")[i]
        feedback = studio.locator(".sys-predict [role=status]")
        choices.filter(has_not_text=correct).first.click()
        expect(feedback).to_contain_text("再想一下")
        extra = studio.get_by_role("button", name="从错例补读")
        extra.click()
        expect(page.locator(".doc-path")).to_have_text("知识体系补全/从错例补读.md")
        expect(page.locator("#prose #" + topic)).to_have_count(1)
        need(page.evaluate("history.state.fragment") == topic, "错例补读锚点错误")
        page.go_back()
        expect(seek).to_have_value("0")
        studio.get_by_role("button", name=correct, exact=True).click()
        expect(feedback).to_contain_text("判断正确")
        expect(extra).to_be_hidden()
        studio.get_by_role("button", name="下一步", exact=True).press("Enter")
        expect(feedback).to_be_empty()
        expect(seek).to_have_value("1")
        studio.get_by_role("button", name="上一步").click()
        expect(seek).to_have_value("0")
        seek.press("End")
        expect(studio.locator(".sys-predict strong")).to_contain_text(("6.67", "108", "无人值班")[i])
        seek.press("ArrowLeft")
        expect(choices.first).to_be_visible()
        studio.get_by_role("button", name="重置").click()
        expect(seek).to_have_value("0")
        studio.locator(".alg-edit").click()
        field = studio.locator(".sys-settings input").first
        field.fill("invalid")
        field.press("Enter")
        expect(studio.locator("[role=alert]")).to_contain_text("仍是上次有效的参数")
        expect(seek).to_have_value("0")
        studio.locator(".alg-edit").click()
        studio.locator(".alg-edit").click()
        expect(field).not_to_have_value("invalid")
        field.fill(("4,1,5", "200", "BAAB")[i])
        if i == 2:
            studio.locator(".sys-settings select").select_option("guard")
        else:
            studio.locator(".sys-settings input").last.fill(("3", "202+4,201+3,200+1,203+5,202+4")[i])
        field.press("Enter")
        expect(studio.locator("[role=alert]")).to_be_empty()
        seek.press("End")
        result = studio.locator(".sys-predict strong")
        expected = ("7.33", "208", "B")[i]
        expect(result).to_contain_text(expected)
        for width in (320, 390, 768, 1360):
            page.set_viewport_size({"width": width, "height": 860})
            page.evaluate("applyTheme(innerWidth===390 ? 'orbit' : 'day')")
            page.evaluate("document.fonts.ready.then(()=>new Promise(requestAnimationFrame))")
            need(page.evaluate("""() => ['main','body','.sys-page','.sys-visual','.sys-settings'].every(s=>{
                const el = document.querySelector(s); return el.scrollWidth <= el.clientWidth+1;
            })"""), f"{topic} {width}px 页面溢出")
        studio.get_by_role("button", name="读讲义").click()
        expect(page.locator(".doc-path")).to_have_text(f"知识体系补全/系统推演/{topic}.md")
        page.go_back()
        expect(result).to_contain_text(expected)
        studio.get_by_role("button", name="换一道独立题").click()
        expect(page.locator("#prose #practice")).to_have_count(1)
        need(page.evaluate("history.state.fragment") == "practice", "独立题锚点错误")
        page.locator('#prose a[href*="answers/"]').first.click()
        expect(page.locator(".doc-path")).to_have_text(f"answers/系统推演/{topic}.md")
        page.get_by_role("button", name="回到推演", exact=True).click()
        expect(result).to_contain_text(expected)
        studio.get_by_role("button", name="课程地图", exact=True).click()
        expect(page.locator(".kg-map select")).to_have_value(unit)
        page.locator(".kg-traces").get_by_role("button", name=title, exact=True).click()
        expect(result).to_contain_text(expected)
        path, = (KB / "topics").glob("*/" + origin + ".md")
        page.evaluate("path=>loadDoc(path)", path.relative_to(KB).as_posix())
        page.locator("#prose .alg-launch").filter(has_text=title).press("Enter")
        expect(result).to_contain_text(expected)
        studio.locator(".alg-options button").nth(1).click()
        expect(seek).to_have_value("0")
        seek.press("End")
        expect(result).to_contain_text(("4.67", "106", "B")[i])


def main():
    check_lessons()
    check_models()
    from playwright.sync_api import expect, sync_playwright

    class Handler(Server):
        vendor = reader_assets.load(KB.parent / ".reader-cache")

        def log_message(self, *_):
            pass

    need(Handler.vendor, "请先运行 python3 reader.py --prepare-offline")
    with TemporaryDirectory() as folder, ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server, \
            patch.object(study, "LOG", Path(folder) / "test.jsonl"), patch.object(study, "read_log", return_value=[]), \
            patch.object(reader, "DB_PATH", Path(folder) / "unused.db"):
        base = f"http://localhost:{server.server_port}/"
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with sync_playwright() as driver:
                browser = driver.chromium.launch(executable_path=shutil.which("chromium"))
                page = browser.new_page(viewport={"width": 1360, "height": 860})
                page.set_default_timeout(10000)
                page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base)
                           else route.abort())
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(base)
                with offline_session(page):
                    check_reader(page, expect)
                browser.close()
                need(not errors, str(errors))
                need(not study.LOG.exists(), "推演不能写入学习进度")
        finally:
            server.shutdown()
            thread.join()
    print("PASS 三门系统推演离线导航、键盘、参数、预测、回退、独立题与窄屏")


if __name__ == "__main__":
    main()
