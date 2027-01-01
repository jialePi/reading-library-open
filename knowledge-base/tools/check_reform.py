"""Run the reviewed new lesson examples and synthetic browser journeys."""
from contextlib import redirect_stdout
from datetime import date, timedelta
from http.server import ThreadingHTTPServer
from io import StringIO
from itertools import product
import json
from pathlib import Path
import re
import shutil
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from unittest.mock import patch
from urllib.request import urlopen

from project_checks import KB

sys.path.insert(0, str(KB.parent))
import reader
import reader_assets
import study


def examples():
    for folder, expected in [
        ("知识体系补全", ["入站\n出站", "05 5", "23 5", "零", "2", "['a', '', 'b']",
                    "{'甲': 4}", "6", "缺数字"]),
        ("answers", ["红\n绿\n黄", "007 7", "0812 20", "冰点", "1 2\n2 2\n3 6",
                     "['A', '', 'C', '']", "{'数学': 0, '语文': 5} True False", "9 9", "2"])
    ]:
        text = (KB / folder / "启蒙.md").read_text(encoding="utf8")
        for code, target in zip(re.findall(r"```python\n(.*?)```", text, re.S), expected, strict=True):
            out = StringIO()
            with redirect_stdout(out):
                exec(code, {})
            assert out.getvalue().strip() == target, code
    text = (KB / "answers/迁移挑战.md").read_text(encoding="utf8")
    code, = re.findall(r"```python\n(.*?)```", text, re.S)
    ns = {}
    exec(code, ns)
    for name, cases, wrong in [
        ("station", [([-2,-5,0,-5],4), ([-7],1), ([0,0],2), ([-3,-2],1)],
         [lambda v:v.index(max(v))+1, lambda v:v.index(min(v))+1, lambda v:4]),
        ("forecast", [([2,4,9,1],[3,5]), ([0,0],[]), ([2,6,4],[4]), ([3,0,0,1],[1.5,1])],
         [lambda v:[sum(v)/len(v)]*(len(v)-2), lambda v:[3,5]])]:
        assert all(ns[name](v) == expected for v,expected in cases)
        for mutant in wrong:
            assert any(mutant(v) != expected for v,expected in cases)
    print("PASS 18 段启蒙例题与参考解、8 组迁移输入、5 个错解")
    for size in range(1, 6):
        for values in product((-2, 0, 3), repeat=size):
            last_min = size - values[::-1].index(min(values))
            assert ns["station"](list(values)) == last_min, values
        if size >= 2:
            for values in product((0, 3), repeat=size):
                expected = [sum(values[:i]) / i for i in range(2, size)]
                assert ns["forecast"](list(values)) == expected, values
    print("PASS 气象站 363 组、工时预测 60 组枚举")


def split_recovery(browser, base):
    """Exercise two isolated tabs sharing one synthetic localStorage."""
    from playwright.sync_api import expect
    ctx = browser.new_context(service_workers="block", viewport={"width":320, "height":740})
    ctx.set_default_timeout(5000)
    errors = []

    def challenge():
        page = ctx.new_page()
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(base)
        page.locator(".course-panel .split-direct").click()
        return page

    owner = challenge()
    keep = owner.locator(".split-exam input")
    keep.check()
    other = challenge()
    fields = owner.locator(".split-exam textarea")
    for field, value in zip(fields.all(), ['"5|0|".split("|")', "['5','0','']", "末尾空项"], strict=True):
        field.fill(value)
    owner.get_by_role("button", name="核对首答").click()
    fields.last.fill("右侧没有字符，末项是空字符串")
    retry = owner.get_by_role("button", name="换题重试")
    expect(retry).to_be_visible()
    expect(owner.get_by_role("button", name="下一步 · 循环与累加")).to_be_hidden()
    assert not owner.evaluate("pilot.checked || pilot.pass")
    owner.reload()
    expect(retry).to_be_visible()
    retry.click()
    saved = owner.evaluate("JSON.parse(localStorage.getItem(pilotKey))")
    assert len(saved["attempts"]) == 1 and saved["index"] == 1
    assert saved["attempts"][0]["answer"][2] == "末尾空项"

    remote_keep = other.locator(".split-exam input")
    remote_field = other.locator(".split-exam textarea").first
    expect(remote_keep).not_to_be_checked()
    remote_field.fill("另一页的临时作答")
    other.once("dialog", lambda dialog: dialog.dismiss())
    remote_keep.click()
    expect(remote_keep).not_to_be_checked()
    assert other.evaluate("JSON.parse(localStorage.getItem(pilotKey))") == saved
    keep.uncheck()
    remote_field.fill("改动后也只留在此页")
    assert other.evaluate("localStorage.getItem(pilotKey)") is None
    keep.check()
    # Simulate consent removal before the asynchronous notification is delivered.
    owner.evaluate("localStorage.removeItem(pilotKey)")
    fields.first.fill("本页的临时作答")
    assert owner.evaluate("localStorage.getItem(pilotKey)") is None
    expect(keep).not_to_be_checked()
    assert fields.first.input_value() == "本页的临时作答"
    owner.evaluate("""() => localStorage.setItem(pilotKey, JSON.stringify({
      attempts:[], index:0, active:true, pass:1, start:"2020-01-01", due:"2020-01-02"
    }))""")
    owner.reload()
    expect(owner.get_by_role("button", name="下一步 · 循环与累加")).to_be_visible()
    for field, value in zip(fields.all(), ['"5|0|".split("|")', "['5','0']", "漏空项"], strict=True):
        field.fill(value)
    owner.get_by_role("button", name="核对首答").click()
    expect(owner.get_by_text("浏览器拆分 · 需复习", exact=False)).to_be_visible()
    expect(owner.get_by_role("button", name="下一步 · 循环与累加")).to_be_hidden()
    broken = json.dumps({"attempts": [None], "index": 0})
    owner.evaluate("raw => localStorage.setItem(pilotKey, raw)", broken)
    keep.uncheck()
    assert owner.evaluate("localStorage.getItem(pilotKey)") == broken
    owner.reload()
    expect(owner.locator("#split-storage")).to_contain_text("无法读取")
    fields.first.fill("新的作答")
    assert owner.evaluate("localStorage.getItem(pilotKey)") == broken
    owner.once("dialog", lambda dialog: dialog.accept())
    keep.check()
    assert owner.evaluate("JSON.parse(localStorage.getItem(pilotKey)).draft[0]") == "新的作答"
    owner.evaluate("""() => {
      Storage.prototype.setItem = () => { throw new DOMException("full", "QuotaExceededError"); };
    }""")
    fields.first.fill("本页保留")
    expect(keep).not_to_be_checked()
    expect(owner.locator("#split-storage")).to_contain_text("保存失败")
    assert owner.evaluate("JSON.parse(localStorage.getItem(pilotKey)).draft[0]") == "新的作答"
    assert not errors, errors
    ctx.close()
    print("PASS 拆分首答改动后换题、保留首答、两页冲突与取消保存")


def journeys(browser, base, log):
    from playwright.sync_api import expect
    ctx = browser.new_context(viewport={"width":1360, "height":860})
    p = ctx.new_page()
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.set_default_timeout(8000)
    def click(label):
        p.get_by_role("button", name=label, exact=True).first.click()
    def see(label):
        p.get_by_text(label, exact=False).first.wait_for()
    def solve(raw, sep, wrong=False):
        fields = raw.split(sep)
        values = [repr(raw)+'.split('+repr(sep)+')', repr(fields[:-1] if wrong else fields),
                  '末尾分隔符右侧没有字符，保留空项']
        for field, value in zip(p.locator('.split-exam textarea').all(), values, strict=True):
            field.fill(value)
        click("核对首答")
    p.goto(base)
    p.locator("[data-nav=lab]").click()
    p.locator('.lab-weeks [data-week="W2"]').click()
    click("返回学习首页")
    click("动手写代码")
    expect(p.locator('.lab-tabs [data-method="summarize"]')).to_have_attribute("aria-pressed", "true")
    click("返回学习首页")
    for label in ["第 1 讲 · 输出记录", "下一讲 · 整数运算与字符串拼接", "下一讲 · 字符串拆分与空字段", "运行两行"]:
        click(label)
    see('["10","","25"]')
    click("合上示例，独立作答")
    assert not p.locator('textarea').first.input_value()
    p.locator('.split-exam input').check()
    solve('5|0|','|',True)
    see('右边也有一格')
    click("回看先画格，再运行")
    click("合上示例，独立作答")
    click("换题重试")
    click("查看参考答案")
    solve('7:0:',':')
    see("练习正确")
    assert not p.evaluate('pilot.pass')
    click("换题重试")
    solve("9;0;",";")
    p.locator('.split-exam button',has_text='我确认').press("Enter")
    see("暂通过")
    saved = p.evaluate('pilot')
    assert saved['pass'] == 1 and len(saved['attempts']) == 3
    p.wait_for_function("navigator.serviceWorker.controller !== null")
    for offline in [False, True, False]:
        ctx.set_offline(offline)
        p.reload()
        see("下一步 · 循环与累加")
        assert p.evaluate('pilot') == saved
    click('下一步 · 循环与累加')
    see("循环与累加")
    p = ctx.new_page()
    p.set_default_timeout(8000)
    p.goto(base)
    p.locator(".course-panel .split-direct").click()
    click('换题重试')
    click('第一条线索')
    see('两侧画格')
    click('返回首页')
    expect(p.locator(".today .hero")).to_be_visible()
    expect(p.locator(".hero-actions button")).to_have_count(1)
    expect(p.locator(".course-panel .split-direct", has_text="拆分")).to_have_count(1)
    click("继续拆分自测")
    expect(p.locator(".split-exam")).to_be_visible()
    click("返回首页")
    print("PASS 跟练、错答回补、看解换题、解释自评、断网重开、直接验收")
    units = study.curriculum()
    today = date.today()
    def record(code, offset=0):
        return dict(id=code, day=(today-timedelta(days=offset)).isoformat(),
                    score='2222', answer=False, critical=False, evidence='fixture')
    def write(rows):
        log.write_text(''.join(json.dumps(row)+'\n' for row in rows))
    route = study.order(units, "M10")
    def check_plan(target):
        expected = study.plan(units, target, study.read_log(log,units), today)
        with urlopen(base+'api/plan?target='+target) as response:
            data = json.load(response)
        for key in expected:
            assert data[key] == expected[key]
        out = StringIO()
        with patch.object(sys,'argv',['study.py','plan',target]), redirect_stdout(out):
            study.main()
        assert 'exam '+expected['next']['id'] in out.getvalue()
        displayed = p.evaluate("""async target => {
          const result = await (await fetch('/api/plan?target=' + target)).json();
          return result.rows.map(r => r.id);
        }""", target)
        assert displayed == [r["id"] for r in expected["rows"]]
        print(target, '→', expected['next']['id'])
    for code in ['all','G1','M10','P1']:
        check_plan(code)
    for n in [0,route.index('B2'),len(route)]:
        write([record(code) for code in route[:n]])
        click('我的路线')
        choice = p.locator('#study-target')
        choice.select_option("M10")
        diag = p.locator('details',has_text="已有基础？为 M10").first
        diag.locator('summary').first.click()
        diag.locator('textarea').nth(1).fill("3条，总和3")
        diag.get_by_text('独立答对',exact=True).nth(1).click()
        diag.get_by_text('不会',exact=True).last.click()
        expect(diag).to_contain_text('补练函数与作用域')
        assert len(study.read_log(log,units)) == n
        if n != route.index('B2'):
            click("返回学习首页")
            continue
        p.get_by_label("在此浏览器保存目标和分支").check()
        click('设为学习目标')
        expect(p.locator('[data-now] strong')).to_have_text('B2')
        check_plan("M10")
        choice.select_option('P1')
        click("返回学习首页")
        expect(p.locator('.overline').first).to_contain_text('目标 M10')
        expect(p.locator('.overline').first).to_contain_text('B2')
        expect(p.locator(".hero .minute-example, .hero .split-direct, .hero .home-lab")).to_have_count(0)
        expect(p.locator(".course-panel .split-direct")).to_have_count(1)
        click("课程地图")
        expect(p.locator('.kg-now')).to_contain_text('B2')
        click('我的路线')
        for goal in ['P1','M10']:
            choice.select_option(goal)
            click('设为学习目标')
            p.reload()
            expect(choice).to_have_value(goal)
        expect(p.locator('[data-now] strong')).to_have_text('B2')
        click("返回学习首页")
    write([record(c,14) for c in ('W1 G1 G2 G3 M05 M02 M01 M13 M15 M16 M20 M21').split()])
    check_plan("M10")
    click("错题与复习")
    expect(p.locator('.review-row')).to_have_count(12)
    see('余下 9 项')
    before = log.read_bytes()
    click('本次暂缓')
    assert log.read_bytes() == before
    assert p.locator('.review-list details .review-row[data-task=W1]').count() == 1
    write([*map(json.loads,before.splitlines()),record("W1")])
    click('返回学习首页')
    click('错题与复习')
    see('余下 8 项')
    assert not p.locator('.review-list .review-row[data-task=W1]').count()
    assert not errors, errors
    print("PASS 诊断、分支浏览、目标持久化、14 天后 12 项复习与暂缓")
    # Walk each stage from the unit page, then open a prerequisite and go back.
    click('返回学习首页')
    click('从零开始 10 个入门单元')
    p.locator("#prose").get_by_role("link", name="查看作品路线").click()
    works = "知识体系补全/作品路线.md"
    for col in [0,2]:
        for i in range(8):
            expect(p.locator('.doc-path')).to_have_text(works)
            link = p.locator("#prose tbody tr").nth(i).locator("td").nth(col).locator("a").first
            link.click()
            expect(p.locator(".doc-path")).not_to_have_text(works)
            expect(p.locator("#prose h1").first).to_be_visible()
            p.go_back()
    print("PASS 八个作品入口与八个回补入口及返回")
    click("返回学习首页")
    # A fresh direct challenge must accept the exact answer, but only after self-rating.
    fresh = browser.new_context(service_workers="block", viewport={"width":360,"height":760})
    direct = fresh.new_page()
    direct.set_default_timeout(8000)
    direct.goto(base)
    direct.get_by_role("button", name="字符串拆分自测", exact=True).click()
    inputs = direct.locator(".split-exam textarea")
    for i, value in enumerate(['"5|0|".split("|")', "['5','0','']", "末尾竖线后没有字符，第三项是空字符串"]):
        assert not inputs.nth(i).input_value()
        inputs.nth(i).fill(value)
    direct.get_by_role("button", name="核对首答").click()
    assert not direct.evaluate("pilot.pass")
    direct.locator(".split-exam button",has_text="我确认").press("Enter")
    assert direct.evaluate("pilot.pass") == 1
    assert not direct.evaluate("localStorage.getItem(pilotKey)")
    assert direct.locator(".split-exam").evaluate("el => el.scrollWidth <= el.clientWidth")
    fresh.close()
    # Keep the synthetic overdue terminal log out of the editor test.
    write([])
    # A valid Python program outside the local subset must not create a retry.
    click("返回学习首页")
    p.locator("[data-nav=lab]").click()
    editor = p.locator("#lab-code")
    raw = p.locator("#lab-input")
    ctx.set_offline(True)
    p.evaluate("window.checkedRuns = []; addEventListener('lab-attempt', e => checkedRuns.push(e.detail.reason))")
    def attempt(program, reason):
        editor.fill(program)
        raw.fill("0,5")
        n = p.evaluate("checkedRuns.length")
        editor.press("Control+Enter")
        p.wait_for_function("n => checkedRuns.length > n", arg=n)
        assert p.evaluate("checkedRuns.at(-1)") == reason
        assert editor.input_value() == program
    attempt("def summarize(raw): import math", "unsupported")
    see("下载原稿")
    click("错题与复习")
    see("今天没有积压")
    click("返回学习首页")
    p.locator("[data-nav=lab]").click()
    attempt("def summarize(raw): return raw.split(',)", "syntax")
    click("给我一条提示")
    see("英文标点")
    zero = """def summarize(raw):
    count = 0
    for x in raw.split(','):
        if int(x) > 0:
            count += 1
    return count, 5, 5"""
    for _ in range(2):
        attempt(zero, "wrong")
        click("给我一条提示")
        see("遇到零")
    see("再试一个小例子")
    click("换这个输入")
    assert raw.input_value() == "0"
    click("返回原题")
    assert raw.input_value() == "0,5" and editor.input_value() == zero
    click("错题与复习")
    expect(p.locator('.review-row[data-task=W1]')).to_have_count(1)
    print("PASS 断网语法提示、零值回补、原稿恢复、超出语法范围免记错题")
    ctx.close()


if __name__ == "__main__":
    examples()
    if "--browser" in sys.argv:
        from playwright.sync_api import sync_playwright
        with TemporaryDirectory() as folder, ThreadingHTTPServer(("127.0.0.1",0),reader.Handler) as server, \
                patch.object(reader.Handler,"vendor",reader_assets.load(KB.parent/".reader-cache")), \
                patch.object(study,"LOG",Path(folder)/"attempts.jsonl"), sync_playwright() as pw:
            Thread(target=server.serve_forever,daemon=True).start()
            try:
                browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
                base = f"http://localhost:{server.server_port}/"
                split_recovery(browser, base)
                journeys(browser, base, study.LOG)
                browser.close()
            finally:
                server.shutdown()
