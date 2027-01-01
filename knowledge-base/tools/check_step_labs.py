"""逐步核对梯度、BFS 和阅读器离线操作。"""
from fractions import Fraction
from http.server import ThreadingHTTPServer
from itertools import product
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from unittest.mock import patch

from project_checks import KB, need


def gradient_trace(x, y, rate):
    # 直接用距最低点的闭式公式，避免逐步重复前端的减法。
    rows = []
    for k in range(5):
        u = (x - 2) * (1 - 2 * rate) ** k
        v = (y + 1) * (1 - 4 * rate) ** k
        rows.append(dict(x=float(u + 2), y=float(v - 1), dx=float(2 * u), dy=float(4 * v),
                         loss=float(u ** 2 + 2 * v ** 2)))
    return rows


def layer_trace(graph, start):
    # 分层构造下一层，各步队列是当前层未处理部分加上下一层已发现部分。
    layer = [start]
    distance = [-1] * len(graph)
    distance[start] = 0
    rows = [dict(queue=layer, distance=distance.copy(), added=layer, out=None)]
    depth = 0
    while layer:
        following = []
        depth += 1
        for i, u in enumerate(layer):
            added = [v for v in graph[u] if distance[v] < 0]
            for v in added:
                distance[v] = depth
            following.extend(added)
            rows.append(dict(queue=layer[i+1:] + following, distance=distance.copy(), added=added, out=u))
        layer = following
    return rows


def check_models():
    points = [(0, 0), (0, -1), (2, 0), (2, -1), (-2, 1)]
    gradients = [[x, y, k / 4, gradient_trace(x, y, Fraction(k, 4))]
                 for (x, y), k in product(points, range(5))]
    graphs = dict(diamond=[[1, 2], [3], [3], []], swap=[[2, 1], [3], [3], []],
                  loop=[[1, 2], [3], [3, 0], []], direct=[[1, 2, 3], [3], [3], []],
                  cut=[[1, 2], [], [], []])
    searches = [[g, start, layer_trace(g, start)] for g, start in product(graphs.values(), range(4))]
    # 所有三站有向图，含自环、回边及孤立点。
    for mask in range(1 << 9):
        g = [[v for v in range(3) if mask & (1 << (3 * u + v))] for u in range(3)]
        searches.extend([g, s, layer_trace(g, s)] for s in range(3))
    source = (KB / "examples/step_labs.html").read_text(encoding="utf-8")
    model = source.split("<script>", 1)[1].split("const $ = id =>", 1)[0]
    checks = r"""
const {deepStrictEqual: same} = require("node:assert");
const [cases, layouts, searches] = JSON.parse(require("node:fs").readFileSync(0, "utf8"));
same(graphs, layouts);
for (const [x, y, rate, rows] of cases) same(gradient(x,y,rate), rows);
for (const [g, start, rows] of searches) same(search(g,start), rows);
for (const raw of ["−0.5，2", "(-1/2, 2)", "-.5,2"]) same(verdict(raw, [-0.5,2], false), "correct");
for (const raw of ["0", "1/0,2", "1,", "NaN,2", "1+2,3"]) same(verdict(raw, [0,2], false), "invalid");
for (const raw of ["空", "[]"]) same(verdict(raw, [], true), "correct");
for (const raw of ["", "1,,2", "-1", "4", "3,"]) same(verdict(raw, [], true), "invalid");
same(verdict("1,2", [2,1], true), "retry");
same(verdict("[2,1]", [2,1], true), "correct");
"""
    subprocess.run(["node", "-e", model + checks], timeout=20, check=True,
                   input=json.dumps([gradients, graphs, searches]).encode())
    print(f"PASS 梯度闭式复算 {len(gradients)} 组，分层核对 BFS {len(searches)} 组，含初始状态及全部中间步骤")


def check_browser(browser, server, expect):
    base = f"http://localhost:{server.server_port}/"
    errors = []
    context = browser.new_context()
    page = context.new_page()
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(base)
    page.wait_for_function("navigator.serviceWorker.controller !== null")
    server.shutdown()
    server.server_close()
    context.set_offline(True)
    need(page.reload().from_service_worker, "未从离线缓存启动")
    page.get_by_role("button", name="梯度与图搜索 数学与算法练习", exact=True).press("Enter")
    page.get_by_role("link", name="梯度更新", exact=True).first.press("Enter")
    page.wait_for_url("**/step-labs#gradient")
    feedback = page.locator("#feedback")
    guess = page.locator("#guess")
    state = page.locator("#state")
    next_step = page.locator("#next")

    def narrow():
        for width in (320, 375, 768, 1152):
            page.set_viewport_size({"width": width, "height": 780})
            need(page.evaluate("document.body.scrollWidth <= innerWidth"), f"{width} px 溢出")
        page.set_viewport_size({"width": 320, "height": 780})

    narrow()
    expect(page.locator("#prev")).to_be_disabled()
    guess.fill("1,1")
    guess.press("Enter")
    expect(feedback).to_contain_text("再试一次")
    expect(state).to_contain_text("损失 6")
    guess.fill("1,−1")
    guess.press("Enter")
    expect(feedback).to_contain_text("预测相符")
    next_step.press("Enter")
    expect(state).to_contain_text("损失 1")
    expect(guess).to_have_value("")
    page.locator("#prev").press("Enter")
    expect(state).to_contain_text("损失 6")
    page.locator("#rate").press("ArrowDown")
    next_step.press("Enter")
    expect(state).to_contain_text("(2, -2)")
    page.locator("#reset").press("Enter")
    expect(page.locator("#rate")).to_have_value("0.5")
    expect(page.locator("tbody tr")).to_have_count(1)
    page.locator("#rate").select_option("1")
    for _ in range(4):
        next_step.press("Enter")
    expect(next_step).to_be_disabled()
    expect(state).to_contain_text("损失 13126")
    narrow()
    page.locator("#back").press("Enter")
    page.get_by_role("link", name="图搜索", exact=True).first.press("Enter")
    page.wait_for_url("**/step-labs#bfs")
    guess.fill("1,2")
    guess.press("Enter")
    expect(feedback).to_contain_text("预测相符")
    next_step.press("Enter")
    expect(state).to_contain_text("队列 [1, 2]")
    page.locator("#prev").press("Enter")
    expect(state).to_contain_text("队列 [0]")
    page.locator("#graph").select_option("loop")
    page.locator("#start").select_option("2")
    for queue in ("3,0", "0", "1", "空"):
        guess.fill(queue)
        guess.press("Enter")
        expect(feedback).to_contain_text("预测相符")
        next_step.press("Enter")
    expect(state).to_contain_text("[1, 2, 0, 1]")
    expect(next_step).to_be_disabled()
    narrow()
    page.locator("#reset").press("Enter")
    expect(state).to_contain_text("队列 [2]")
    page.locator("#graph").select_option("cut")
    next_step.press("Enter")
    expect(page.locator("#finish")).to_contain_text("无法到达")
    page.locator("[data-mode=gradient]").press("Enter")
    expect(page.locator("#rate")).to_have_value("0.25")
    expect(page.locator("#step")).to_have_text("第 0 步")
    page.locator("#back").press("Enter")
    expect(page.locator(".doc-path")).to_have_text("知识体系补全/梯度与图搜索.md")
    need(not errors, str(errors))
    context.close()


def main():
    check_models()
    from playwright.sync_api import expect, sync_playwright
    sys.path.insert(0, str(KB.parent))
    import reader
    import reader_assets
    import study

    assets = reader_assets.load(KB.parent / ".reader-cache")
    need(assets, "请先运行 python3 reader.py --prepare-offline")
    with TemporaryDirectory() as tmp, patch.object(study, "LOG", Path(tmp) / "test.jsonl"), \
            patch.object(reader.Handler, "vendor", assets), \
            ThreadingHTTPServer(("127.0.0.1", 0), reader.Handler) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            with sync_playwright() as driver:
                browser = driver.chromium.launch(executable_path=shutil.which("chromium"))
                check_browser(browser, server, expect)
                print("PASS Chromium", browser.version, "离线进入、预测、前进与回退、改参、重置、键盘、窄屏、返回讲义")
                browser.close()
        finally:
            server.shutdown()
            worker.join()


if __name__ == "__main__":
    main()
