"""Optional offline browser checks for maintainers. No personal browser or log."""
from http.server import ThreadingHTTPServer
from pathlib import Path
import re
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


def click(page, name):
    button = page.get_by_role("button", name=name, exact=True)
    if name in {"实例课", "返回学习首页", "课程地图", "自学小课", "我的路线", "自测", "错题与复习"} and not button.is_visible():
        toggle = page.locator("#toggle-nav")
        if toggle.is_visible() and toggle.get_attribute("aria-expanded") == "false":
            toggle.click()
    button.click()


def pick(page, question, correct):
    index = (question["answer"] + (0 if correct else 1)) % 3
    page.locator(".quiz-choices span").get_by_text(question["options"][index], exact=True).click()
    page.locator(".quiz-feedback").wait_for()


def check_display(page, expect):
    page.set_viewport_size({"width": 1280, "height": 800})
    toggle = page.locator("#toggle-nav")
    rail = page.locator("#rail")
    settings = page.locator("#reading-style")
    expect(toggle).to_have_attribute("aria-expanded", "true")
    expect(page.locator(".hero .primary")).to_have_css("border-radius", "8px")
    expect(page.locator(".hero .primary")).to_have_css("background-color", "rgb(94, 106, 210)")
    toggle.click()
    click(page, "第 1 讲 · 输出记录")
    expect(page.locator("#prose h1")).to_have_text("标准输出与执行顺序")
    expect(rail).to_be_hidden()

    # Start in daylight. A preview must not replace the user's saved choice.
    expect(page.locator("html.day")).to_have_count(1)
    expect(page.locator("body")).to_have_css("background-color", "rgb(246, 247, 247)")
    click(page, "显示设置")
    settings.get_by_label("深色").check()
    expect(page.locator("html.day")).to_have_count(0)
    expect(page.locator("body")).to_have_css("background-color", "rgb(1, 1, 2)")
    page.keyboard.press("Escape")
    expect(page.locator("html.day")).to_have_count(1)
    expect(page.locator("body")).to_have_css("background-color", "rgb(246, 247, 247)")
    expect(rail).to_be_hidden()
    page.keyboard.press("Escape")
    expect(rail).to_be_visible()

    click(page, "显示设置")
    settings.get_by_label("深色").check()
    click(settings, "应用")
    page.reload()
    expect(page.locator("html:not(.day) #prose.prose")).to_be_visible()
    click(page, "显示设置")
    settings.get_by_label("浅色").check()
    settings.get_by_label("较大").check()
    settings.get_by_label("宽松").check()
    click(settings, "应用")
    page.reload()
    expect(page.locator("html.day #prose.prose")).to_have_css("font-size", "18px")
    expect(page.locator("#prose")).to_have_css("line-height", "37.8px")
    page.set_viewport_size({"width": 360, "height": 760})
    expect(toggle).to_have_attribute("aria-expanded", "false")
    toggle.click()
    expect(rail).to_be_visible()
    page.keyboard.press("Escape")
    expect(toggle).to_be_focused()
    expect(rail).to_be_hidden()

    toggle.click()
    click(page, "全部讲义")
    groups = page.locator(".library details")
    expect(page.locator(".library details[open]")).to_have_count(1)
    expect(page.locator(".library [role=status]")).to_contain_text(f"{groups.count()} 组")
    page.get_by_label("跳转到分组").select_option(index=2)
    expect(groups.nth(1).locator("summary")).to_be_focused()
    expect(groups.nth(1).locator("button").first).to_be_visible()
    page.get_by_label("筛选讲义标题").fill("Z01")
    expect(page.locator(".library .nav-item", has_text="Z01").first).to_be_visible()

    click(page, "搜索")
    page.locator("#q").fill("#8")
    page.keyboard.press("Control+k")
    expect(page.locator("#q")).to_be_focused()
    expect(page.locator("#q")).to_have_value("#8")
    expect(page.locator("#sidebar")).to_be_empty()
    toggle.click()
    click(page, "安装与运行指南")
    expect(page.locator("#crumbs strong")).to_have_text("安装与运行指南")
    windows = page.get_by_role("cell", name="Windows", exact=True).first
    need(windows.evaluate("""el => {
      const range = document.createRange();
      range.selectNodeContents(el);
      return range.getClientRects().length === 1;
    }"""), "安装指南中 Windows 被断词")


def check_home(page, expect):
    import json
    from datetime import date, timedelta

    panel = page.locator(".today")
    expect(panel).to_contain_text("标准输出与执行顺序")
    expect(panel).not_to_contain_text("优先复测")
    need(not page.evaluate("localStorage.length"), "首次访问不能自动保存记录")
    hero = panel.locator(".hero")
    expect(hero.locator("h1")).to_have_text("写个程序，统计学习时长")
    expect(hero.locator(".overline")).to_contain_text("第 1 周")
    expect(hero.locator(".overline")).not_to_contain_text("G1")
    expect(hero.locator(".minute-example code")).to_have_text(["10, 0, 25", "10,,25"])
    expect(hero).to_contain_text("35 分钟")
    expect(hero).to_contain_text("最长 25 分钟")
    expect(hero).to_contain_text("第 2 条漏填")
    click(panel, "第 1 讲 · 输出记录")
    examples = [("见到你了", 'print("见到你了")'), ("05,3", "整数相加　8"),
                ("4,,9", "（空项）"), ("7,0,2", "最后输出　3 9"),
                ("3,４", "第 2 项"), ("5,8,8,1", "用 > 留下第 2 条，用 >= 留下第 3 条")]
    for number, answer in enumerate("BACBCA", 1):
        expect(page.locator(".doc-path")).to_have_text(f"知识体系补全/编程第一步/{number:02}.md")
        if number == 1:
            expect(page.locator("#prose h1")).to_have_text("标准输出与执行顺序")
        choices = page.locator(".prediction button")
        expect(choices).to_have_count(3)
        solution = page.locator("#prose details[open] > summary", has_text="核对预测")
        expect(solution).to_have_count(0)
        index = "ABC".index(answer)
        hints = set()
        for wrong in ((index + 1) % 3, (index + 2) % 3):
            choices.nth(wrong).click()
            feedback = page.locator("#prose [role=status]", has_text="再试一次")
            expect(feedback).to_be_visible()
            hints.add(feedback.inner_text())
            expect(solution).to_have_count(0)
        need(len(hints) == 2, "两种误解应得到不同的提示")
        choices.nth(index).click()
        expect(page.locator("#prose [role=status]", has_text="答对了")).to_be_visible()
        expect(solution).to_be_visible()
        value, expected = examples[number - 1]
        sample = page.locator(".try-data")
        sample.locator("input").fill(value)
        click(sample, "查看结果")
        expect(sample.locator("output")).to_contain_text(expected)
        click(sample, "还原示例")
        expect(sample.locator("output")).to_be_empty()
        page.locator(".continue-lesson").click()
    expect(page.locator("#第-1-周独立写出一个小程序")).to_be_in_viewport()
    page.locator("#prose").get_by_text("从输入到可验证的小程序", exact=True).first.click()
    expect(page.locator("#prose h1")).to_have_text("从输入到可验证的小程序")
    click(page, "书签")
    click(page, "保存当前位置")
    click(page.locator("#bookmark-panel"), "关闭")
    page.locator("#prose").get_by_text("独立参考答案", exact=True).click()
    expect(page.locator("#prose h1")).to_contain_text("参考答案")
    page.go_back()
    page.locator("#prose").get_by_role("link", name="第 2 周", exact=True).click()
    expect(page.locator("#第-2-周理解数据引用与运行成本")).to_be_in_viewport()
    click(page, "自学小课")
    page.locator("#cat-q").fill("Moffat")
    page.locator("#lessons button[data-book='1']").click()
    expect(page.locator("#prose details[open]")).to_have_count(0)
    for title in ("核对思路", "来源与边界"):
        page.locator("#prose summary", has_text=title).click()
    expect(page.locator("#prose details[open]")).to_have_count(2)
    expect(page.locator("#prose details[open]").last).to_contain_text("Alistair Moffat")
    click(page, "搜索")
    page.locator("#q").fill("非负权最短路径与可核对路径见证")
    page.locator("#q").press("Enter")
    page.locator(".hit button").first.click()
    page.locator("#prose").get_by_role("link", name="#21", exact=True).click()
    expect(page.locator("#prose details[open]")).to_contain_text("原书单 #21")
    click(page, "返回学习首页")
    click(page, "错题与复习")
    click(page, "薄弱项 · 精练回练")
    expect(page.locator(".drill-board")).to_contain_text("待回练 0")
    # Simulate a return visit using synthetic evidence in a temporary directory.
    row = dict(id="M05", score="2222", critical=False, answer=False, evidence="private-test")
    rows = [dict(row, day=(date.today() - timedelta(days=n)).isoformat()) for n in (31, 30, 24)]
    study.LOG.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    try:
        other = page.context.new_page()
        other.goto(page.url)
        click(other, "我的路线")
        other.locator("#study-target").select_option("M05")
        click(other, "设为学习目标")
        click(other, "返回学习首页")
        today = other.locator(".today")
        expect(today).to_contain_text("优先复测 · M05")
        expect(today.locator(".hero .minute-example, .hero .split-direct, .hero .home-lab")).to_have_count(0)
        expect(today).not_to_contain_text("private-test")
        today.locator(".due-list summary").click()
        today.locator(".due-list details button").click()
        expect(other.locator("a#day30")).to_be_in_viewport()
        click(other, "返回学习首页")
        today.get_by_text("接着读 · 从输入到可验证的小程序").click()
        expect(other.locator("#prose h1")).to_have_text("从输入到可验证的小程序")
        other.close()
    finally:
        study.LOG.unlink()
    click(page, "返回学习首页")
    expect(panel).to_contain_text("标准输出与执行顺序")
    expect(panel).not_to_contain_text("优先复测")
    click(page, "书签")
    click(page, "清除书签")
    click(page.locator("#bookmark-panel"), "关闭")
    expect(panel.locator(".resume")).to_be_hidden()


def check_route(page, expect):
    click(page, "课程地图")
    expect(page.locator(".stage-link")).to_have_count(8)
    units = page.locator(".unit-link")
    expect(units).to_have_count(1)
    codes = units.evaluate_all("nodes => nodes.map(node => node.dataset.code)")
    need(codes == study.order(study.curriculum(), "all")[:1], "课程地图首阶段应按先修顺序排列")
    page.locator(".stage-link").nth(2).click()
    page.locator(".unit-link[data-code=M05]").click()
    expect(page.locator(".module-page")).to_be_visible()
    lectures = reader.build_tree()["modules"]["M05"]["items"]
    expect(page.locator(".lecture-link")).to_have_count(len(lectures))
    page.locator(".open-lab").click()
    expect(page.locator(".doc-path")).to_have_text("知识体系补全/起步实验/M05.md")
    click(page, "我的路线")
    click(page, "查看全部课程")
    rows = page.locator("#study-list strong")
    expect(rows).to_have_count(49)
    need(rows.all_text_contents() == study.order(study.curriculum(), "all"), "八阶段顺序")
    expect(page.locator("#study-list h2")).to_have_count(8)
    for i, code in [(1, "G1"), (8, "M05")]:
        rows.nth(i).click()
        if code == "G1":
            expect(page.locator(".doc-path")).to_have_text("知识体系补全/G1.md")
        else:
            click(page, "查看补练与复测要求")
            expect(page.locator("#m05")).to_be_in_viewport()
            page.go_back()
            expect(page.locator(".module-page")).to_be_visible()
        page.go_back()
        expect(page.locator("#study-target")).to_have_value("all")


def check_shared_navigation(browser, base, expect):
    """A dialog or preview in another tab must not delete the newer choice."""
    context = browser.new_context(service_workers="block", viewport={"width": 1280, "height": 800})
    context.set_default_timeout(5000)
    context.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base)
                  else route.abort())
    tabs = context.new_page(), context.new_page()
    errors = []
    for tab in tabs:
        tab.on("pageerror", lambda e: errors.append(str(e)))
        tab.goto(base)
        click(tab, "第 1 讲 · 输出记录")
        expect(tab.locator("#prose h1")).to_have_text("标准输出与执行顺序")
    old, owner = tabs
    click(old, "书签")
    click(old, "保存当前位置")
    owner.evaluate("() => loadDoc('课程地图.md')")
    click(owner, "书签")
    click(owner, "保存当前位置")
    expect(old.locator("#bookmark-panel [role=status]")).to_contain_text("重新打开")
    expect(old.locator("#save-place")).to_be_disabled()
    expect(old.get_by_role("button", name="清除书签")).to_be_disabled()
    click(old.locator("#bookmark-panel"), "关闭")
    click(old, "书签")
    expect(old.locator("#saved-place")).to_contain_text("接着读 · 课程地图")
    # Simulate a change before the asynchronous storage event arrives.
    old.evaluate("localStorage.removeItem(bookmarkKey)")
    click(old, "保存当前位置")
    need(owner.evaluate("readBookmark()") is None, "旧弹窗恢复了已清除的书签")
    for tab, target in zip(tabs, ("M10", "P1")):
        click(tab.locator("#bookmark-panel"), "关闭")
        click(tab, "我的路线")
        tab.locator("#study-target").select_option(target)
        tab.locator("details", has_text="已有基础？为 " + target).first.wait_for()
    label = "在此浏览器保存目标和分支"
    owner.get_by_label(label).check()
    click(owner, "设为学习目标")
    expect(owner.locator(".goal-label")).to_contain_text("目标 P1 · 本机保存")
    click(old, "设为学习目标")
    expect(old.locator(".goal-label")).to_contain_text("目标 M10 · 本页有效")
    need(old.evaluate("JSON.parse(localStorage.getItem(goalKey)).target") == "P1",
         "临时目标删除了另一页已保存的目标")
    old.get_by_label(label).check()
    old.once("dialog", lambda dialog: dialog.dismiss())
    click(old, "设为学习目标")
    need(old.evaluate("JSON.parse(localStorage.getItem(goalKey)).target") == "P1",
         "取消替换仍改写了另一页的目标")
    old.get_by_label(label).check()
    old.once("dialog", lambda dialog: dialog.accept())
    click(old, "设为学习目标")
    expect(owner.get_by_label(label)).not_to_be_checked()
    expect(owner.locator("#study-target")).to_have_value("P1")
    expect(owner.locator(".goal-label")).to_contain_text("本页有效")
    expect(old.locator(".goal-label")).to_contain_text("目标 M10 · 本机保存")
    owner.reload()
    expect(owner.get_by_label(label)).to_be_checked()
    old.get_by_label(label).uncheck()
    click(old, "设为学习目标")
    expect(owner.get_by_label(label)).not_to_be_checked()
    click(owner, "设为学习目标")
    need(old.evaluate("localStorage.getItem(goalKey)") is None, "旧路线重新启用了保存")
    need(not errors, str(errors))
    context.close()
    print("PASS 书签弹窗与学习目标跨页改动、仅本页预览、明确替换与取消保存")


def check_modules(page, bank, expect):
    click(page, "自测")
    page.evaluate("() => { window.print = () => {}; }")
    for code, items in bank.items():
        page.locator(".quiz select").select_option(code)
        click(page, "打印三题")
        choices = [f"{letter}.  {option}" for q in items for letter, option in zip("ABC", q["options"])]
        need(page.locator("#worksheet section div").all_text_contents() == choices, f"{code} 纸笔版顺序")
        sheet = page.locator("#worksheet").text_content()
        need(not any(text in sheet for q in items for text in q["feedback"]), f"{code} 试卷出现答案")
        page.evaluate("window.dispatchEvent(new Event('afterprint'))")
        click(page, "开始三题")
        for i, item in enumerate(items):
            expect(page.locator(".quiz-prompt")).to_have_text(item["prompt"])
            pick(page, item, True)
            expect(page.locator(".correct span")).to_have_text(item["options"][item["answer"]])
            expect(page.locator(".quiz-feedback")).to_contain_text(item["feedback"][item["answer"]])
            click(page, "查看小结" if i == 2 else "下一题")
        expect(page.locator(".quiz h1")).to_have_text("本轮答对 3 / 3")
        click(page, "回到选题")


def check_retry(page, bank, expect):
    key = "reading-library/retry/v1"
    need(page.evaluate("k => localStorage.getItem(k)", key) is None, "不得默认保存错题")
    page.locator(".quiz input").check()
    other = page.context.new_page()
    other.goto(page.url)
    other.locator("#prose h1").wait_for()
    click(other, "自测")
    expect(other.locator(".quiz input")).to_be_checked()
    other.locator(".quiz select").select_option("M09")
    click(other, "开始三题")
    first, second, _ = bank["M09"]
    pick(other, first, False)
    expect(page.locator(".quiz-retry")).to_contain_text("回练 · 1")
    other.locator(".quiz-actions .quiz-link").click()
    expect(other.locator(".doc-path")).to_have_text(first["target"].split("#")[0])
    other.go_back()
    expect(other.locator(".incorrect")).to_be_visible()
    click(page, "错题回练 · 1")
    pick(page, first, True)
    click(page, "查看小结")
    click(page, "回到选题")
    expect(page.locator(".quiz-retry")).to_be_disabled()
    page.locator(".quiz input").uncheck()
    click(other, "下一题")
    pick(other, second, False)
    click(other, "回到选题")
    expect(other.locator(".quiz input")).not_to_be_checked()
    need(other.evaluate("k => localStorage.getItem(k)", key) is None, "另一标签页恢复了已清除的记录")
    other.reload()
    expect(other.locator(".quiz-retry")).to_be_disabled()


def check_drill_reader(page, expect):
    # Work in a clean context. Check a leading zero and both sides of a manual self-rating.
    key = "reading-library.drills.v1"
    page.locator(".quiz select").select_option("M05")
    click(page, "本模块分步精练")
    expect(page.locator(".drill-check")).to_have_count(4)
    page.locator(".doc-nav select").select_option("k2")
    group = page.locator(".drill-check").nth(1)
    field = group.locator("input")
    import drill_bank
    wrong, advice = drill_bank.retries()["M05", "k2"]
    field.fill(wrong)
    field.press("Enter")
    expect(group.locator("[role=status]")).to_contain_text(advice)
    field.fill("11111")
    field.press("Enter")
    expect(group.locator("[role=status]")).to_contain_text("不同")
    field.fill("011111")
    field.press("Enter")
    expect(group.locator("[role=status]")).to_contain_text("一致")
    click(page.locator(".drill-mark").nth(1), "打印本组")
    sheet = page.locator("#drill-sheet")
    need(sheet.locator("h3").count() == 2 and not sheet.locator("details, input, form").count(),
         "精练打印范围或提示隔离")
    page.evaluate("window.dispatchEvent(new Event('afterprint'))")
    page.get_by_role("link", name="核对第 2 组", exact=True).click()
    fold = page.locator("#prose details[open]")
    expect(fold.locator("summary")).to_contain_text("第 2 组")
    click(fold, "借助提示")
    click(fold, "回练清单与保存")
    expect(page.locator(".drill-list button")).to_contain_text("M05 · 2")
    need(page.evaluate("k => localStorage.getItem(k)", key) is None, "精练默认不能保存")
    checkbox = page.locator(".drill-board input[type=checkbox]")
    checkbox.check()
    kept = page.evaluate("k => JSON.parse(localStorage.getItem(k))", key)
    need(kept.keys() == {"version", "items"} and list(kept["items"]) == ["M05.k2"]
         and kept["items"]["M05.k2"].keys() == {"state", "day"}, "精练记录含额外字段")
    with page.expect_download() as saved:
        click(page, "导出自评")
    page.reload()
    expect(checkbox).to_be_checked()
    page.locator(".drill-list button").click()
    expect(page.locator("a#k2")).to_be_in_viewport()
    mark = page.locator(".drill-mark").nth(1)
    click(mark, "清除此组")
    click(mark, "回练清单与保存")
    upload = page.locator(".drill-board input[type=file]")
    upload.set_input_files({"name": "bad.json", "mimeType": "application/json", "buffer": b'{"version":1,"items":{"bad":0}}'})
    expect(page.locator(".drill-board")).to_contain_text("导入失败")
    upload.set_input_files(saved.value.path())
    expect(page.locator(".drill-list button")).to_contain_text("M05 · 2")
    other = page.context.new_page()
    other.goto(page.url)
    other.locator("#prose h1").wait_for()
    click(other, "自测")
    other.locator(".quiz select").select_option("M05")
    click(other, "本模块分步精练")
    second = other.locator(".drill-mark").nth(1)
    expect(second.locator("[aria-pressed=true]")).to_have_text("借助提示")
    click(second, "独立完成")
    expect(page.locator(".drill-board strong")).to_contain_text("独立完成 1")
    checkbox.uncheck()
    click(second, "需要重做")
    need(other.evaluate("k => localStorage.getItem(k)", key) is None, "另一标签页恢复了已删除的自评")
    other.close()


def check_variant_reader(page, expect):
    import variants

    click(page, "自测")
    page.locator(".quiz select").select_option("M05")
    click(page, "换数据练")
    dialog = page.locator("#variant")
    field = dialog.locator("#variant-seed")
    field.fill("0")
    field.press("Enter")
    expect(dialog.locator("#variant-status")).to_contain_text("整数")
    field.fill("17")
    field.press("Enter")
    task = variants.generate("M05", 17)
    expect(dialog.locator("#variant-prompt")).to_have_text(task.prompt)
    answer = page.get_by_label("变式短答")
    answer.fill(task.answer)
    answer.press("Enter")
    expect(dialog.locator("#variant-feedback")).to_contain_text("一致")
    expect(dialog.locator("details[open]")).to_have_count(0)
    dialog.locator("summary").last.click()
    expect(dialog.locator("#variant-solution")).to_have_text(task.explanation)
    click(dialog, "下一题号")
    expect(dialog.locator("#variant-status")).to_contain_text("变式 18")
    expect(dialog.locator("details[open]")).to_have_count(0)
    expect(answer).to_have_value("")
    click(dialog, "回到对应知识点")
    expect(page.locator(f"#prose a#k{task.group}")).to_be_in_viewport()


def check_road_compare(page, expect):
    page.set_viewport_size({"width": 375, "height": 850})
    page.evaluate("() => loadDoc('知识体系补全/实例课/M02/05.md')")
    first = page.locator("#case-field-0")
    first.fill("11")
    before = page.evaluate("JSON.stringify(localStorage)")
    page.get_by_role("button", name="对照推演 · 最少路段与最快时间").press("Enter")
    modal = page.locator("dialog.road-compare")
    expect(modal.locator("svg")).to_have_attribute("aria-label", re.compile("店到仓用11分钟"))
    select = modal.locator("select")

    def press(name):
        modal.get_by_role("button", name=name, exact=True).press("Enter")

    def start(case, hops, minutes):
        select.select_option(index=case)
        expect(modal.locator(".rc-panels")).to_have_count(0)
        modal.locator("input").first.fill(hops)
        modal.locator("input").last.fill(minutes)
        press("核对推演")

    def finish():
        for _ in range(6):
            if modal.get_by_role("button", name="下一步").is_disabled():
                break
            press("下一步")

    start(1, "2", "6")
    press("下一步")
    press("下一步")
    expect(modal.locator(".rc-panels section").first).to_contain_text("BFS · 路段 · 仓")
    press("Dijkstra · 用时")
    expect(modal.locator(".rc-change").last).to_contain_text("仓 9 → 5")
    press("上一步")
    expect(modal.locator(".rc-change").last).to_contain_text("仓 ∞ → 9")
    press("重置")
    expect(modal.locator(".rc-controls strong")).to_have_text("0 / 4")
    finish()
    expect(modal.locator(".rc-result")).to_have_text(
        ["店 → 仓 → 站，2 段，10 分钟", "店 → 桥 → 仓 → 站，3 段，6 分钟"])
    need(modal.evaluate("el => el.scrollWidth <= el.clientWidth + 1"), "并排推演溢出")
    page.set_viewport_size({"width": 1280, "height": 920})
    start(2, "2", "6")
    finish()
    expect(modal).to_contain_text("两条路线同为 6 分钟")
    start(3, "不可达", "不可达")
    finish()
    expect(modal.locator(".rc-result")).to_have_text(["不可达", "不可达"])
    start(4, "0", "0")
    finish()
    expect(modal.locator(".rc-result").first).to_contain_text("0 段，0 分钟")
    select.select_option(index=5)
    expect(modal.locator(".rc-warning")).to_contain_text("非负")
    press("回第 5 讲")
    expect(first).to_have_value("11")
    need(page.evaluate("JSON.stringify(localStorage)") == before, "推演不应写入进度")


def check_cases(page, expect):
    click(page, "实例课")
    expect(page.locator(".case-card")).to_have_count(30)
    expect(page.locator(".case-stage")).to_have_count(8)
    expect(page.locator(".case-stage h2").first).to_have_text("第 1 阶段 编程启蒙")
    stage = page.get_by_label("按学习阶段筛选")
    search = page.get_by_label("筛选实例课")
    stage.select_option(label="S1 · 编程启蒙")
    expect(page.locator(".case-stage")).to_have_count(1)
    expect(page.locator(".case-unit")).to_have_count(10)
    expect(page.locator(".case-card")).to_have_count(0)
    search.fill("字符串与拆分")
    expect(page.locator(".case-unit")).to_have_count(1)
    page.locator(".case-unit").click()
    expect(page.locator("#prose h2", has_text="06 字符串与拆分")).to_be_in_viewport()
    page.go_back()
    expect(stage).to_have_value("S1 · 编程启蒙")
    expect(search).to_have_value("字符串与拆分")
    search.fill("学习时长统计器")
    click(page, "入门项目 · 学习时长统计器")
    expect(page.locator("#第-3-次-独立验收")).to_be_in_viewport()
    page.go_back()
    search.fill("")
    stage.select_option(label="S2 · 编程实践")
    expect(page.locator(".case-intro")).to_have_count(0)
    expect(page.locator(".case-card")).to_have_count(2)
    search.fill("M05")
    expect(page.locator(".case-card")).to_have_count(0)
    stage.select_option(index=0)
    expect(page.locator(".case-card")).to_have_count(1)
    page.locator(".case-card .course-link").click()
    page.locator(".case-project").click()
    cards = page.locator(".festival")
    click(cards, "剪辑")
    expect(cards.get_by_role("status")).to_contain_text("还不能剪辑")
    for labels in ("录音 剪辑 海报", "海报 录音 剪辑", "录音 海报 剪辑", "录音 剪辑 海报"):
        for label in labels.split():
            click(cards, label)
        click(cards, "重新排")
    expect(cards.locator("li")).to_have_count(3)
    page.go_back()
    expect(page.locator(".case-project")).to_have_count(1)
    page.go_back()
    expect(search).to_have_value("M05")
    search.fill("分拣站")
    page.locator('.case-card[data-code="M07"] .course-link').click()
    expect(page.locator(".case-link")).to_have_count(6)
    page.locator(".open-lab").click()
    page.locator(".continue-lesson").click()
    expect(page.locator(".doc-path")).to_have_text("知识体系补全/实例课/M07/01.md")
    sample = page.locator(".experiment")
    click(sample, "换成对照组")
    expect(sample.locator("output")).to_contain_text("64.75%")
    sample.locator("input").last.fill("5")
    expect(sample.locator("output")).to_be_empty()
    click(sample, "查看结果")
    expect(sample.locator("output")).to_contain_text("26.87%")
    draft = page.locator(".practice-space textarea")
    draft.fill("test-draft")
    page.locator(".continue-lesson").click()
    expect(page.locator(".doc-path")).to_have_text("知识体系补全/实例课/M07/02.md")
    page.go_back()
    expect(draft).to_have_value("test-draft")
    click(page, "返回课程")
    page.locator(".case-project").click()
    page.locator(".handoff input").first.check()
    page.get_by_role("link", name="独立参考实现").click()
    with page.expect_download() as download:
        page.locator(".source-download").first.click()
    need(download.value.suggested_filename == "M07.py", "实例项目源码下载")
    # Exercise every page and both wrong hints, not just a representative topic.
    counts = page.evaluate("""async () => {
      const count = {lessons:0, projects:0, advanced:0};
      for (const [code, course] of Object.entries(treeData.series)) {
        function check(ok, why) {
          if (!ok) throw new Error(currentPath + " " + why);
        }
        function fits() {
          const main = document.querySelector("main");
          check(main.scrollWidth <= main.clientWidth + 1, "小屏溢出");
        }
        for (const [i, lesson] of course.lessons.entries()) {
          await loadDoc(lesson.path);
          const options = [...document.querySelectorAll(".prediction button")];
          const key = document.querySelector("#prose details");
          const correct = key?.textContent.match(/正确答案是 ([ABC])/);
          check(options.length===3 && correct && !key.open, "预测题结构");
          const answer = "ABC".indexOf(correct[1]), hints = new Set();
          for (const n of [(answer+1)%3, (answer+2)%3]) {
            options[n].click();
            check(!key.open, "错选提前展示答案");
            hints.add(document.querySelector(".feedback").textContent);
          }
          check(hints.size===2, "重试提示重复");
          options[answer].click();
          check(key.open, "答对后无法查看解释");
          const form = document.querySelector(".experiment");
          check(form && form.checkValidity(), "参数默认值");
          const fields = [...form.querySelectorAll("input")];
          const buttons = form.querySelectorAll("button");
          buttons[1].click();
          const result = form.querySelectorAll("output p");
          check(result.length === 2, "对照组缺失");
          check(result[1].textContent.trim() === caseModels[code][i].run(...fields.map(f => f.valueAsNumber)).trim(), "对照组结果");
          fits();
          buttons[2].click();
          check(form.querySelectorAll("output p").length === 1, "原例还原");
          fields[0].value = Number(fields[0].max)+1;
          check(!form.checkValidity(), "越界输入");
          check(document.querySelector(".practice-space textarea"), "缺作答区");
          check(document.querySelector(".continue-lesson").textContent.includes(
            (course.lessons[i+1] || course.project).title), "下一讲指向错误");
          count.lessons++;
        }
        await loadDoc(course.project.path);
        check(document.querySelectorAll(".handoff input:enabled").length === 3, "项目自查");
        fits();
        await loadDoc(course.solution);
        check(document.querySelector(".source-download"), "项目源码");
        fits();
        count.projects++;
        await loadDoc(course.advanced);
        const examples = [...document.querySelectorAll("#prose details")];
        check(examples.length === treeData.modules[code].items.length, "配套题数");
        check(document.querySelectorAll(".practice-space").length === examples.length, "进阶作答区");
        examples.forEach(el => el.open = true);
        fits();
        count.advanced += examples.length;
      }
      return count;
    }""")
    need(counts["lessons"] >= 180 and counts["projects"] == 30 and counts["advanced"] == 179, str(counts))
    need(not page.evaluate("JSON.stringify(localStorage).includes('test-draft')"), "作答不应自动保存")
    print("PASS 实例课、独立项目与进阶实例", counts)


def check_workshops(page, expect):
    page.set_viewport_size({"width": 1280, "height": 840})
    page.locator("[data-nav=workshops]").click()
    page.locator(".workshop-intro summary").click()
    page.get_by_role("link", name="纸盒练习", exact=True).click()
    with page.expect_download() as intro:
        page.get_by_text("下载自测文件", exact=True).click()
    need(intro.value.suggested_filename == "boxes.py", intro.value.suggested_filename)
    need(intro.value.path().read_text(encoding="utf-8") ==
         page.locator("#prose pre > code.language-python").text_content(), "入门自测下载内容有误")
    page.go_back()
    page.get_by_role("link", name="综合练习 · 跨设备阅读时长", exact=True).click()
    with page.expect_download() as capstone:
        page.get_by_text("下载自测文件", exact=True).click()
    need(capstone.value.suggested_filename == "reading.py", capstone.value.suggested_filename)
    page.get_by_role("link", name="逐格复核、参考实现与答辩").click()
    expect(page.locator(".doc-path")).to_have_text("answers/跨设备阅读时长.md")
    expect(page.locator("#prose .expected-output")).to_have_count(1)
    page.locator("[data-nav=workshops]").click()
    page.locator(".workshop-intro summary").click()
    page.get_by_role("link", name="中英术语和小例子", exact=True).click()
    glossary = page.get_by_label("筛选中英术语")
    glossary.fill("shallow copy")
    expect(page.locator(".term-entry:visible")).to_have_count(1)
    page.locator(".term-entry:visible a").click()
    expect(page.locator(".doc-path")).to_have_text("知识体系补全/工程实战/Z02.md")
    page.go_back()
    expect(glossary).to_have_value("shallow copy")
    page.go_back()
    page.get_by_role("link", name="故障复盘", exact=True).click()
    page.get_by_role("link", name="线程都忙，文档不动").click()
    expect(page.locator("#排版")).to_be_in_viewport()
    page.get_by_role("link", name="核对排版题").click()
    expect(page.locator(".doc-path")).to_have_text("answers/故障复盘.md")
    expect(page.locator("#排版")).to_be_in_viewport()
    page.locator("[data-nav=workshops]").click()
    search = page.get_by_label("筛选工程实战")
    search.fill("A01")
    expect(page.locator(".workshop-table:visible tbody tr:visible")).to_have_count(1)
    page.locator(".workshop-table a:visible").click()
    output = page.locator("#prose .expected-output")
    expect(output.first).to_be_visible()
    expect(page.locator(".expected-output[open]")).to_have_count(0)
    output.first.locator("summary").click()
    expect(output.first.locator("pre")).to_be_visible()
    with page.expect_download() as info:
        page.get_by_text("下载程序", exact=True).first.click()
    artifact = info.value
    need(artifact.suggested_filename == "A01-demo-1.py", artifact.suggested_filename)
    code = page.locator("#prose pre > code.language-python").first
    need(artifact.path().read_text(encoding="utf-8") == code.text_content(), "下载内容应与显示的源码相同")
    page.locator(".trace summary").click()
    card = page.locator(".trace-step p")
    expect(card).to_have_count(2)
    page.get_by_role("button", name="核对这一步", exact=True).click()
    expect(card.nth(2)).to_have_text("7 分钟")
    page.locator(".trace-player button").last.press("Enter")
    expect(card).to_have_count(2)
    page.locator(".trace-toggle").click()
    expect(page.locator(".trace table")).to_be_visible()
    page.locator(".trace-toggle").click()
    expect(page.locator(".trace table")).to_be_hidden()
    page.locator(".trace-player button").first.click()
    expect(card.nth(2)).to_have_text("7 分钟")
    page.locator("#prose .practice-space textarea").fill("第一处异常在第 2 行")
    page.locator('#prose a[href*="answers/"][href$="A01.md"]').click()
    expect(page.locator(".doc-path")).to_have_text("answers/工程实战/A01.md")
    page.go_back()
    expect(page.locator("#prose .practice-space textarea")).to_have_value("第一处异常在第 2 行")
    page.go_back()
    expect(search).to_have_value("A01")
    page.set_viewport_size({"width": 360, "height": 760})
    search.fill("可调实验")
    page.locator(".workshop-table a:visible", has_text="A02").click()
    lab = page.locator(".workshop-experiment")
    lab.locator("summary").click()
    slider = lab.get_by_label("第一块字节数")
    expect(slider).to_have_value("2")
    expect(lab.locator(".model-result")).to_contain_text("留存 1 字节")
    lab.get_by_text("代入对照值").click()
    expect(slider).to_have_value("3")
    expect(lab.locator(".model-result")).to_contain_text("留存 2 字节")
    slider.press("End")
    expect(lab.locator(".model-result")).to_contain_text("先输出「A课」")
    lab.get_by_text("恢复原值").click()
    expect(slider).to_have_value("2")
    page.go_back()
    expect(search).to_have_value("可调实验")
    search.fill("M16")
    expect(page.locator(".workshop-table a:visible").first).to_be_visible()
    need(page.locator("#prose").evaluate("el => el.scrollWidth <= el.clientWidth + 1"), "手机实战目录溢出")
    page.keyboard.press("Control+k")
    page.locator("#scope").select_option("workshops")
    page.locator("#q").fill("D01")
    page.locator("#q").press("Enter")
    page.locator(".hit button").first.click()
    expect(page.locator(".doc-path")).to_have_text("知识体系补全/工程实战/D01.md")
    page.evaluate("() => showMap('M26')")
    expect(page.locator(".workshop-link")).to_have_count(3)
    expect(page.locator(".workshop-link").first).to_contain_text("A02")
    page.locator(".module-page .section-head button", has_text="查看相关").click()
    expect(search).to_have_value("M26")
    search.fill("Z01")
    page.locator(".workshop-table a:visible").click()
    page.get_by_text("练习文件 · Z01.py", exact=True).click()
    with page.expect_download() as info:
        page.get_by_text("下载自测文件", exact=True).click()
    starter = info.value
    need(starter.suggested_filename == "Z01.py", starter.suggested_filename)
    text = starter.path().read_text(encoding="utf-8")
    need("raise NotImplementedError" in text and "def _self_test():" in text, "自测文件缺少占位或测试")
    print("PASS 工程实战筛选、推演、可调实验、预期输出、源码与自测下载、题答分离、草稿、返回筛选与手机搜索")


def check_transfer(page, expect):
    counts = page.evaluate("""async () => {
      const exercises = Object.values(treeData.transfer);
      const units = new Set(exercises.map(item => item.path));
      for (const path of units) {
        const items = exercises.filter(item => item.path === path);
        await loadDoc(path);
        const board = document.getElementById("prose");
        if (board.querySelectorAll(".practice-space textarea").length !== items.length ||
            board.querySelector("details") || board.textContent.includes("参考思路")) throw Error(path);
        for (const item of items) {
          if (!board.querySelector("#" + item.fragment)) throw Error(item.fragment);
        }
        await loadDoc("answers/" + path);
        for (const item of items) {
          if (!document.getElementById("a" + item.fragment.slice(1))) throw Error(item.fragment);
        }
        if (document.querySelectorAll("#prose details:not([open])").length !== items.length) throw Error(path);
      }
      const topic = Object.keys(treeData.transfer).find(k => treeData.transfer[k].fragment === "q1");
      await loadDoc(topic);
      return [units.size, exercises.length];
    }""")
    need(counts == [8, 211], str(counts))
    page.get_by_text("换一道题，独立试试", exact=True).click()
    attempt = page.locator("#prose .practice-space textarea")
    attempt.first.fill("test-draft")
    expect(attempt.nth(1)).to_have_value("")
    page.locator("#prose a", has_text="核对本题").first.click()
    expect(page.locator(".doc-path")).to_have_text("answers/迁移题/01.md")
    page.go_back()
    expect(attempt.first).to_have_value("test-draft")
    need(not page.evaluate("JSON.stringify(localStorage).includes('test-draft')"), "迁移题草稿不应自动保存")
    page.evaluate("() => loadDoc('知识体系补全/路线学习记录模板.md')")
    page.get_by_role("link", name="试学记录表", exact=True).click()
    page.wait_for_url("**/field-notes#trial")
    expect(page.locator("#sessionInfo")).to_be_visible()
    print("PASS 211 道迁移题、分离解答、返回草稿和试学入口")


def main():
    try:
        from playwright.sync_api import expect, sync_playwright
    except ImportError:
        raise SystemExit("此项选测需要 Playwright 和 Chromium。") from None
    assets = reader_assets.load(KB.parent / ".reader-cache")
    if not assets:
        raise SystemExit("请先运行 python3 reader.py --prepare-offline 准备本地排版组件。")
    bank = quiz_bank.read_bank(study.curriculum())
    with TemporaryDirectory() as folder, ThreadingHTTPServer(("127.0.0.1", 0), reader.Handler) as server, \
            patch.object(reader.Handler, "vendor", assets), patch.object(study, "LOG", Path(folder) / "test.jsonl"):
        base = f"http://localhost:{server.server_port}/"
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with sync_playwright() as driver:
                browser = driver.chromium.launch(executable_path=shutil.which("chromium"))
                check_shared_navigation(browser, base, expect)
                context = browser.new_context(viewport={"width": 360, "height": 760})
                context.set_default_timeout(8000)
                context.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base)
                              else route.abort())
                errors = []
                context.on("page", lambda p: p.on("pageerror", lambda e: errors.append(str(e))))
                page = context.new_page()
                page.goto(base)
                page.locator("#prose h1").wait_for()
                check_home(page, expect)
                check_route(page, expect)
                check_modules(page, bank, expect)
                check_retry(page, bank, expect)
                check_drill_reader(page, expect)
                check_variant_reader(page, expect)
                check_cases(page, expect)
                check_road_compare(page, expect)
                check_workshops(page, expect)
                check_transfer(page, expect)
                display = context.new_page()
                display.goto(base)
                check_display(display, expect)
                browser.close()
                need(not errors, str(errors))
                need(not study.LOG.exists(), "自测不得写入掌握记录")
        finally:
            server.shutdown()
            thread.join()
    print("PASS 入门六讲预测与纠错、课程地图与实验、书签回访、到期复测、小课展开、八阶段导航、90 题互动、30 份打印内容、错题订正、短答、变式、自评导入导出与跨页取消保存")


if __name__ == "__main__":
    main()
