"""Offline reader checks for the prerequisite map, with an empty temporary progress log."""
from collections import defaultdict
from http.server import ThreadingHTTPServer
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from unittest.mock import patch

from project_checks import KB, need

sys.path.insert(0, str(KB.parent))
import reader
import reader_assets
import study


def check_routes(page):
    units = study.curriculum()
    tree = reader.build_tree()
    need(set(tree["requires"]) == set(units), "课程依赖有遗漏")
    need(set(tree["modules"]) == set(tree["labs"]) == {k for k in units if k.startswith("M")}, "缺模块或实验")
    expected = {}
    stages = study.full_route(units)
    for code in stages:
        order = study.order(units, code)
        readings = defaultdict(list)
        for key in order:
            need((KB / units[key].page.partition("#")[0]).is_file(), key + " 缺少讲义")
            if key not in tree["modules"]:
                continue
            need((KB / tree["labs"][key]["path"]).is_file(), key + " 缺少实验")
            for item in tree["modules"][key]["items"]:
                path = item["path"]
                need((KB / path).is_file() and key not in readings[path], f"{key} 断链或重复 {path}")
                readings[path].append(key)
        children = [key for key in stages if code in units[key].needs.replace("|", " ").split()]
        expected[code] = dict(order=order, parents=[k.split("|")[0] for k in units[code].needs.split()],
                              children=children, shared={p: ids for p, ids in readings.items() if len(ids) > 1})

    initial = page.evaluate("history.length")
    actual = page.evaluate("""async () => {
      const plan = await readPlan(), result = {};
      const select = document.querySelector(".kg-map select");
      const ids = cls => [...document.querySelectorAll(cls)].map(el => el.dataset.unit);
      for (const option of select.options) {
        const id = option.value;
        select.value = id;
        select.dispatchEvent(new Event("change"));
        const model = knowledgeMap.route(treeData, plan, id);
        const shared = Object.fromEntries(model.shared.map(item => [item.path, item.codes]));
        if (document.querySelectorAll(".kg-shared").length !== Object.keys(shared).length ||
            ids(".kg-target")[0] !== id || ids(".kg-step[aria-current]")[0] !== model.next.id)
          throw Error(id + " 共读、目标或下一步错误");
        result[id] = {order: ids(".kg-step"), parents: ids(".kg-sources .kg-node"),
                      children: ids(".kg-children .kg-node"), shared};
      }
      return result;
    }""")
    need(actual == expected, "先修图与课程路线或共享讲义不一致")
    need(page.evaluate("history.length") == initial, "切换目标不应增加浏览历史")
    page.evaluate("""async () => {
      const plan = await readPlan();
      function reject(edit, reason) {
        const tree = structuredClone(treeData);
        edit(tree);
        try { knowledgeMap.route(tree, plan, "M10"); }
        catch (err) { if (err.message.includes(reason)) return; throw err; }
        throw Error("漏检 " + reason);
      }
      reject(t => t.requires.M10 = "M11", "成环");
      reject(t => t.requires.M10 = "M99", "找不到");
      reject(t => t.requires.M10 = "M02 M02", "重复");
      reject(t => t.modules.M10.items.push(t.modules.M10.items[0]), "重复");
      reject(t => delete t.labs.M10, "实验入口");
      reject(t => t.requires.P6 = "M12|R2", "成环");
      const next = () => knowledgeMap.route(treeData, plan, "M10").next?.id;
      const row = id => plan.rows.find(r => r.id === id);
      row("M29").status = "练习中";
      const p6 = (via = {}) => knowledgeMap.route(treeData, plan, "P6", via).parents.get("P6");
      if (!p6().includes("M29") || !p6({P6:"M12"}).includes("M12"))
        throw Error("已开始的备选路径和显式分支切换");
      row("M12").passed = 1;
      if (!p6().includes("M12")) throw Error("应优先已通过的分支");
      row("W1").passed = 1;
      if (next() !== "G1") throw Error("未跳过暂通过项");
      Object.assign(row("B2"), {review:true, due:"2025-02-10"});
      Object.assign(row("M11"), {review:true, due:"2025-02-09"});
      if (next() !== "B2") throw Error("应优先复测目标路线内的先修");
      row("B2").review = false;
      plan.rows.forEach(r => r.passed = 4);
      if (next()) throw Error("全部已通过时不应提示缺失先修");
    }""")


def check_time_boundary(page, expect):
    need("M26" in study.curriculum()["M10"].needs.split(), "缺少 M26 → M10")
    page.get_by_role("button", name="查看课程地图", exact=True).click()
    select = page.locator(".kg-map select")
    select.select_option("M10")
    expect(page.locator(".kg-sources [data-unit=M26]")).to_have_count(1)
    trigger = page.locator(".clock-trigger")
    diagram = page.locator(".clock-edge")
    dialog = page.locator(".kg-clock")

    def snapshot():
        return page.evaluate("JSON.stringify([learningGoal, history.state.atlasVia, localStorage])")

    def answer(key):
        dialog.locator("select").select_option(key)
        check = dialog.get_by_text("核对判断", exact=True)
        expect(check).to_be_disabled()
        expect(dialog.locator(".clock-result")).to_be_empty()
        dialog.locator("textarea").fill("按预测前能否读到表判断")
        check.press("Enter")

    before = snapshot()
    diagram.press("Enter")
    answer("A")
    expect(dialog).to_contain_text("选表正确")
    expect(dialog).to_contain_text("16:40")
    dialog.get_by_text("直接做 M10 独立练习").press("Enter")
    expect(page.locator("#独立练习")).to_be_focused()
    page.go_back()
    expect(select).to_have_value("M10")
    page.set_viewport_size({"width": 375, "height": 840})
    trigger.press("Enter")
    answer("AB")
    expect(dialog).to_contain_text("再看看数据何时可读")
    need(dialog.evaluate("el => el.scrollWidth <= el.clientWidth + 1"), "时间表小屏溢出")
    dialog.get_by_text("补读 M26 · 延迟可见").press("Enter")
    expect(page.locator(".doc-path")).to_contain_text("M26/05.md")
    expect(page.locator("#昨天测到的数字今天早上就一定能用吗")).to_be_focused()
    page.get_by_text("回 M10 换发布时间再试").press("Enter")
    expect(page.locator(".doc-path")).to_contain_text("M10/03.md")
    expect(page.locator("#售票表里写着四点的数据四点半一定读得到吗")).to_be_focused()
    page.get_by_text("重试时间判断").press("Enter")
    expect(dialog).to_contain_text("16:28")
    answer("AB")
    expect(dialog).to_contain_text("选表正确")
    page.keyboard.press("Escape")
    page.go_back()
    page.go_back()
    expect(select).to_have_value("M10")
    trigger.press("Enter")
    dialog.get_by_text("直接做 M10 独立练习").press("Enter")
    expect(page.locator("#独立练习")).to_be_focused()
    page.go_back()
    expect(select).to_have_value("M10")
    need(snapshot() == before, "先修自查修改了进度、目标或分支")


def check_explorer(page, expect):
    units = study.curriculum()
    initial = page.evaluate("[history.length, JSON.stringify(learningGoal), localStorage.length]")
    choice = page.locator(".kg-map select")
    query = page.get_by_role("searchbox", name="搜索课程地图")
    page.locator(".kg-overview").click()
    expect(page.locator(".kg-band")).to_have_count(8)
    codes = page.locator(".kg-band button").all_text_contents()
    need(codes == study.order(units, "all"), "总览八阶段顺序与正式路线不同")
    page.locator(".kg-band button", has_text="M02").click()
    expect(choice).to_have_value("M02")
    expect(page.locator(".kg-index")).not_to_be_visible()
    query.fill("无此入口")
    expect(page.locator(".kg-results")).to_contain_text("未找到")
    query.press("Escape")
    expect(query).to_have_value("")
    query.fill("二分边界")
    page.locator(".kg-results button").first.click()
    expect(choice).to_have_value("M02")
    page.locator(".kg-children [data-unit=M10]").press("Enter")
    expect(choice).to_have_value("M10")
    page.locator(".kg-sources [data-unit=M08]").click()
    expect(choice).to_have_value("M08")
    query.fill("p6")
    query.press("Enter")
    expect(choice).to_have_value("P6")
    page.locator("[data-via=M29]").click()
    expect(page.locator("[data-via=M29]")).to_have_attribute("aria-pressed", "true")
    order = page.locator(".kg-step").evaluate_all("rows => rows.map(b => b.dataset.unit)")
    need(order == study.order(units, "P6", via="M29"), "分支切换应重新计算整个先修路线")
    choice.select_option("R2")
    page.locator("[data-via=P6]").click()
    expect(page.locator(".kg-step[data-unit=M29]")).to_have_count(1)
    expect(page.locator(".kg-step[data-unit=M12]")).to_have_count(0)
    need(page.evaluate("[history.length, JSON.stringify(learningGoal), localStorage.length]") == initial,
         "浏览关系图不应更改目标、导航历史长度或保存记录")
    page.reload()
    expect(choice).to_have_value("R2")
    expect(page.locator("[data-via=P6]")).to_have_attribute("aria-pressed", "true")
    expect(page.locator("[data-via=M29]")).to_have_attribute("aria-pressed", "true")
    page.evaluate("knowledgeMap.open('M02')")
    expect(choice).to_have_value("M02")
    page.locator(".kg-actions .kg-go").last.click()
    expect(page.locator(".module-page h1")).to_have_text(units["M02"].title)
    page.go_back()
    expect(choice).to_have_value("M02")
    check_statuses(page, expect)
    for width in (1390, 1200, 840, 390, 320):
        page.set_viewport_size({"width": width, "height": 860})
        bad = page.evaluate("""() => {
          const select = document.querySelector('.kg-map select'), bad = [];
          for (const code of ['M02', 'B1', 'M10', 'P6', 'R1', 'R3']) {
            select.value = code;
            select.dispatchEvent(new Event("change"));
            if ([...document.querySelectorAll('.kg-map, .kg-body, .kg-canvas, .kg-node')].some(
              el => el.scrollWidth > el.clientWidth + 1 || el.getBoundingClientRect().right > innerWidth
            )) bad.push(code);
          }
          return bad;
        }""")
        need(not bad, f"{width}px 关系图越界 {bad}")
        if width <= 390:
            expect(page.locator(".kg-now")).to_be_in_viewport()
    page.set_viewport_size({"width": 1340, "height": 800})


def check_statuses(page, expect):
    """Exercise status precedence without touching the local progress log."""
    page.evaluate("""async () => {
      const plan = await readPlan();
      const row = id => plan.rows.find(x => x.id === id);
      Object.assign(row("G3"), {status:"暂通过", passed:1, due:"2025-01-01", review:true, action:"次日重做"});
      Object.assign(row("M05"), {status:"已掌握", passed:4});
      Object.assign(row("M02"), {status:"练习中"});
      const holder = document.createElement("div");
      holder.id = "atlas-fixture";
      // Use the reader's content width. A direct flex child of body collapses
      // to the padding of the inline-size container.
      document.querySelector("main").prepend(holder);
      await knowledgeMap.mount(holder, plan);
    }""")
    fixture = page.locator("#atlas-fixture")
    try:
        expect(fixture.locator(".kg-now")).to_contain_text("优先复测 · G3")
        expect(fixture.locator("progress")).to_have_attribute("value", "1")
        fixture.locator(".kg-overview").click()
        expect(fixture.locator(".kg-band [data-state=passed]")).to_have_text("M05")
        expect(fixture.locator(".kg-band [data-state=started]")).to_have_text("M02")
        expect(fixture.locator(".kg-band [data-state=due]")).to_have_text("G3")
        pair = fixture.locator(".project-preview")
        pair.evaluate("el => { el.open = true; }")
        expect(pair.locator("[data-course=M05] .preview-state")).to_have_text("已通过")
        expect(pair.locator("[data-course=G3] .preview-state")).to_have_text("待复测")
        expect(pair.locator("[data-course=W1] .preview-state")).to_have_text("未学")
        expect(pair.locator(".preview-next")).to_contain_text("一起先练 G3")
        expected = set(study.order(study.curriculum(), "M02"))
        need(set(fixture.locator(".kg-on-path").all_text_contents()) == expected, "总览未按所选路线高亮")
    finally:
        fixture.evaluate("el => el.remove()")


def check_project_preview(page, expect):
    page.set_viewport_size({"width": 375, "height": 820})
    page.get_by_role("button", name="查看课程地图", exact=True).click()
    preview = page.locator(".project-preview")
    preview.locator("summary").first.press("Enter")
    columns = preview.locator(".preview-columns details")
    expect(columns).to_have_count(3)
    units = study.curriculum()

    def ids(i):
        return set(columns.nth(i).locator(".preview-row").evaluate_all(
            "rows => rows.map(x => x.dataset.course)"))

    def snapshot():
        return page.evaluate("JSON.stringify([learningGoal, localStorage])")

    before = snapshot()
    left, right = (set(study.order(units, target)) for target in ("P1", "P2"))
    shared = {"W1", "G1", "G2", "G3", "M05", "M16"}
    need((len(left), len(right)) == (14, 17), "P1、P2 课程表有变")
    need(ids(0) == left & right == shared, "共同课程重复或缺失")
    need(ids(1) == left - right and ids(2) == right - left, "单侧课程不匹配")
    for i in (1, 2):
        columns.nth(i).locator("summary").press("Enter")
    need(preview.evaluate("el => el.scrollWidth <= el.clientWidth + 1"), "对比面板窄屏溢出")
    preview.get_by_text("交换左右", exact=True).press("Enter")
    need(ids(0) == shared and ids(1) == right - left and ids(2) == left - right, "交换分组错误")
    preview.locator(".preview-next button").first.press("Enter")
    page.get_by_text("返回项目对比", exact=True).press("Enter")
    expect(preview.locator(".preview-pickers select").first).to_have_value("P2")
    expect(columns).to_have_count(3)
    preview.locator(".preview-pickers select").first.select_option("P6")
    for via in ("M12", "M29"):
        preview.locator(".preview-options select").first.select_option(via)
        need(ids(0) | ids(1) == set(study.order(units, "P6", via=via)), "P6 路线未随选项变化")
        need(ids(0) | ids(2) == left, "另一侧路线被改变")
    need(before == snapshot(), "项目预览修改了目标或进度")

    result = page.evaluate("""async () => {
      const plan = structuredClone(await readPlan());
      const pair = [{id:"P1"}, {id:"P2"}];
      const split = () => knowledgeMap.splitProjects(treeData, plan, pair);
      const shared = split().groups[0];
      Object.assign(shared[0], {passed:1, status:"已掌握"});
      Object.assign(shared[1], {passed:1, review:true, due:"2025-01-01"});
      const due = split().next === shared[1];
      for (const row of shared) Object.assign(row, {passed:1, review:false});
      const {left,right,next} = split();
      return [due, !next, !!left.next, !!right.next];
    }""")
    need(all(result), "待复测优先和无共同待练项回退")
    page.set_viewport_size({"width": 1340, "height": 800})


def check_reader(page, expect):
    page.locator("button[data-nav=map]").click()
    target = page.locator(".kg-map select")
    target.wait_for()
    check_routes(page)
    check_explorer(page, expect)
    target.select_option("M10")
    expect(page.locator(".kg-note")).to_contain_text("13 项")
    expect(page.locator(".kg-now")).to_contain_text("标准输出与执行顺序")
    page.locator(".kg-route summary").click()
    for width in (1340, 768, 360, 320):
        page.set_viewport_size({"width": width, "height": 800})
        need(page.locator(".kg-map").evaluate("""el => el.scrollWidth <= el.clientWidth &&
             el.getBoundingClientRect().right <= innerWidth"""), f"{width}px 课程先修图越界")
    page.locator(".kg-step[data-unit=B2]").click()
    expect(page.locator("#b2")).to_be_in_viewport()
    expect(page.locator(".kg-back")).to_be_in_viewport()
    page.locator(".kg-back").click()
    expect(page.locator(".doc-path")).to_have_text("知识体系补全/起步实验/M10.md")
    page.go_back()
    expect(page.locator(".doc-path")).to_have_text("知识体系补全/数学桥接.md")
    page.go_back()
    expect(target).to_have_value("M10")
    page.locator(".kg-task").click()
    expect(page.locator(".doc-path")).to_have_text("知识体系补全/编程第一步/01.md")
    expect(page.locator(".kg-back")).to_contain_text("M10")
    page.evaluate("() => loadDoc('课程地图.md')")
    expect(target).to_have_value("M10")
    page.locator("#prose").get_by_role("link", name="八个阶段", exact=True).click()
    expect(page.locator("#八个阶段")).to_be_in_viewport()
    expect(target).to_have_count(1)


def check_ai_atlas(page, expect):
    from urllib.parse import unquote

    page.set_viewport_size({"width": 1340, "height": 860})
    page.locator("button[data-nav=map]").click()
    page.get_by_role("button", name="AI 开发路线", exact=True).click()
    seen = set()
    for index, count in enumerate((3, 6)):
        panel = page.locator(".atlas-panel").nth(index)
        expect(panel.locator(".atlas-stop")).to_have_count(count)
        for number in range(count):
            panel.locator(".atlas-stop").nth(number).click()
            title = panel.locator(".atlas-title").inner_text()
            task = panel.get_by_role("link", name="独立练习")
            path = unquote(task.get_attribute("href")).split("#")[0]
            seen.add(path)
            task.click()
            expect(page.locator(".doc-path")).to_have_text(path)
            expect(page.locator("#独立练习")).to_be_in_viewport()
            page.locator("#独立练习 + .atlas-back").click()
            panel.get_by_role("link", name="参考解").click()
            expect(page.locator(".doc-path")).to_have_text(path.replace("知识体系补全/", "answers/"))
            page.locator(".atlas-back").first.click()
            expect(panel.locator(".atlas-title")).to_have_text(title)
    need(len(seen) == 9, "AI 路线章节重复")
    page.set_viewport_size({"width": 375, "height": 800})
    page.locator(".atlas-lab input").fill("2")
    expect(page.locator(".atlas-lab").first).to_contain_text("48 B")
    page.locator(".atlas-lab select").select_option(index=1)
    expect(page.locator(".atlas-lab").last).to_contain_text("预订 0 次")
    need(page.locator("main").evaluate("m => m.scrollWidth <= m.clientWidth"), "AI 路线窄屏溢出")


def main():
    try:
        from playwright.sync_api import expect, sync_playwright
    except ImportError:
        raise SystemExit("此项选测需要 Playwright 和 Chromium。") from None
    assets = reader_assets.load(KB.parent / ".reader-cache")
    if not assets:
        raise SystemExit("请先运行 python3 reader.py --prepare-offline 准备本地排版组件。")
    with TemporaryDirectory() as folder, ThreadingHTTPServer(("127.0.0.1", 0), reader.Handler) as server, \
            patch.object(reader.Handler, "vendor", assets), patch.object(study, "LOG", Path(folder) / "test.jsonl"):
        base = f"http://localhost:{server.server_port}/"
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with sync_playwright() as driver:
                browser = driver.chromium.launch(executable_path=shutil.which("chromium"))
                page = browser.new_page(viewport={"width": 1340, "height": 800})
                page.set_default_timeout(8000)
                page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base)
                           else route.abort())
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(base)
                page.locator("#prose h1").wait_for()
                preview = browser.new_page()
                preview.goto(base)
                preview.locator("#prose h1").wait_for()
                check_project_preview(preview, expect)
                preview.close()
                check_reader(page, expect)
                check_ai_atlas(page, expect)
                boundary = browser.new_page(viewport={"width": 1340, "height": 810})
                boundary.goto(base)
                boundary.locator("#prose h1").wait_for()
                check_time_boundary(boundary, expect)
                boundary.close()
                browser.close()
                need(not errors, str(errors))
                need(not study.LOG.exists(), "打开练习不应写入进度")
        finally:
            server.shutdown()
            thread.join()
    print("PASS 49 项知识地图与双向依赖、分支预览、搜索、跨课共读、到期复测、M10 → B2 → M10、文字导航与窄屏")


if __name__ == "__main__":
    main()
