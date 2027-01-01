"""本机记录工具选测。仅使用合成日期、文字和四秒静音，不产生真人试学或口答证据。"""
import io
import json
import shutil
import wave

from project_checks import KB, need


def check_widths(page):
    for width in (1240, 965, 720, 320, 390):
        page.set_viewport_size({"width": width, "height": 900})
        need(page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"),
             f"{width}px 下页面横向溢出")


def check_trials(page, expect):
    expect(page.locator("#reviewProgress")).to_contain_text("来源待选")
    page.locator("#origin").select_option("模拟试学")
    page.locator("#start").fill("2020-03-01")
    dates = ("2020-02-26", "2020-02-27", "2020-03-01", "2020-03-03", "2020-03-08", "2020-03-31")
    inputs = {
        "before": "私有预期", "after": "私有结果", "issue": "私有卡点",
        "elapsed": "41", "setup": "4", "rest": "2", "hints": "0",
    }
    status = page.locator("#sessionInfo")
    for i, day in enumerate(dates):
        if i:
            page.locator("#next").click()
        if i == 3:
            page.locator("#day3").fill("2020-03-01")
            expect(status).to_contain_text("提前练习")
        page.locator(f"#day{i}").fill(day)
        for key, value in inputs.items():
            page.locator(f"#{key}{i}").fill(value)
        page.locator(f"#mode{i}").select_option("独立完成")
        expect(status).to_contain_text("35 分钟")

    progress = page.locator("#progress")
    expect(progress).to_contain_text("6 / 6")
    closed = page.locator("#reviewProgress")
    expect(closed).to_contain_text("0 / 3")
    steps = page.locator("#steps button")
    for i in (3, 4, 5):
        steps.nth(i).click()
        page.locator(f"#outcome{i}").select_option("闭卷通过")
        expect(status).to_contain_text("延期补测" if i == 3 else "如期复测")
        expect(closed).to_contain_text(f"{i - 2} / 3")
    # 第一次补测与第二次同一天，不能连续推进。前次失败或未记录也不能跳过。
    steps.nth(3).click()
    page.locator("#day3").fill("2020-03-08")
    expect(steps.nth(4)).to_contain_text("提前练习")
    expect(closed).to_contain_text("1 / 3")
    page.locator("#day3").fill("2020-03-03")
    page.locator("#outcome3").select_option("闭卷未通过")
    expect(status).to_contain_text("2020-03-04")
    expect(steps.nth(4)).to_contain_text("前次未通过，重试后重新安排")
    expect(steps.nth(4)).to_contain_text("本次不推进")
    expect(closed).to_contain_text("0 / 3")
    page.locator("#outcome3").select_option("闭卷通过")
    steps.nth(5).click()
    page.locator("#mode5").select_option("看解后练习")
    expect(status).to_contain_text("仅练习")
    expect(closed).to_contain_text("2 / 3")
    page.locator("#mode5").select_option("独立完成")
    page.locator("#hints5").fill("2")
    expect(status).to_contain_text("提示")
    expect(progress).to_contain_text("5 / 6")
    page.locator("#mode5").select_option("借助提示")
    expect(progress).to_contain_text("6 / 6")
    expect(closed).to_contain_text("2 / 3")
    steps.nth(4).click()
    page.locator("#outcome4").select_option("闭卷未通过")
    expect(closed).to_contain_text("1 / 3")
    check_widths(page)


def attach_silence(page, expect):
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(8000)
        wav.writeframes(b"\x00" * (4 * 8000 * 2))
    page.locator("#file").set_input_files({
        "name": "私有音频.wav", "mimeType": "audio/wav", "buffer": buffer.getvalue(),
    })
    expect(page.locator("#audioInfo")).to_contain_text("00:04")


def check_oral(page, expect):
    page.locator("#oralTab").click()
    expect(page.locator("#rubric")).to_be_visible()
    attach_silence(page, expect)
    for i in range(5):
        page.locator(f"#mark{i}").click()
        expect(page.locator(f"#stamp{i}")).to_have_value("00:00")
        page.locator(f"#score{i}").select_option("2")
        page.locator(f"#why{i}").fill("私有理由")
    page.locator("#back0").click()
    result = page.locator("#result")
    blockers = [page.locator("#redo0"), page.locator("#redo1")]
    for blocker in blockers:
        blocker.select_option("否")
    expect(result).to_contain_text("达到建议通过线")
    for blocker in blockers:
        blocker.select_option("是")
        expect(result).to_contain_text("必须重做")
        blocker.select_option("否")
    page.locator("#stamp1").fill("00:05")
    expect(result).to_contain_text("检查时间点")
    page.locator("#stamp1").fill("00:01")
    expect(result).to_contain_text("10 / 10")
    check_widths(page)


def download(page, selector):
    with page.expect_download() as event:
        page.locator(selector).click()
    return event.value.path().read_text(encoding="utf-8")


def check_exports(page, expect):
    summary = download(page, "#summary")
    need("35 分钟" in summary and "10 / 10" in summary, "匿名汇总缺少时长或分数")
    need("模拟试学" in summary and "1 / 3" in summary and "闭卷未通过" in summary
         and "仅练习" in summary and "延期补测" in summary, "试学来源或闭卷结果不准确")
    need(not any(s in summary for s in ("私有", "2020-", "00:01", "wav")), "匿名汇总泄露私有数据")
    draft = download(page, "#draft")
    need("私有预期" in draft and "私有音频" not in draft, "草稿缺少记录或包含音频名")
    invalid = json.loads(draft)
    invalid["values"]["score1"] = "10"
    upload = page.locator("#importFile")
    upload.set_input_files({
        "name": "bad.json", "mimeType": "application/json", "buffer": json.dumps(invalid).encode(),
    })
    expect(page.locator("#notice")).to_contain_text("无法导入")
    expect(page.locator("#score1")).to_have_value("2")
    upload.set_input_files({
        "name": "good.json", "mimeType": "application/json", "buffer": draft.encode(),
    })
    expect(page.locator("#notice")).to_contain_text("已恢复")
    expect(page.locator("#reviewProgress")).to_contain_text("模拟试学 · 按序闭卷通过 1 / 3")
    expect(page.locator("#result")).to_contain_text("待选择")
    attach_silence(page, expect)
    expect(page.locator("#result")).to_contain_text("达到建议通过线")
    old = json.loads(draft)
    for key in ("origin", "outcome3", "outcome4", "outcome5"):
        del old["values"][key]
    upload.set_input_files({
        "name": "old.json", "mimeType": "application/json", "buffer": json.dumps(old).encode(),
    })
    expect(page.locator("#reviewProgress")).to_contain_text("来源待选 · 按序闭卷通过 0 / 3")
    expect(page.locator("#progress")).to_contain_text("6 / 6")
    expect(page.locator("#before0")).to_have_value("私有预期")


def main():
    try:
        from playwright.sync_api import expect, sync_playwright
    except ImportError:
        raise SystemExit("此项选测需要 Playwright 和 Chromium。") from None

    html = (KB / "examples" / "field_notes.html").read_text(encoding="utf-8")
    errors = []

    def block_network(route):
        errors.append(f"非预期网络请求 {route.request.url}")
        route.abort()

    with sync_playwright() as driver:
        with driver.chromium.launch(executable_path=shutil.which("chromium")) as browser:
            context = browser.new_context(offline=True)
            context.route("http://**/*", block_network)
            context.route("https://**/*", block_network)
            page = context.new_page()
            page.set_default_timeout(8000)
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.set_content(html)
            check_trials(page, expect)
            check_oral(page, expect)
            check_exports(page, expect)
            context.close()
    need(not errors, str(errors))
    print("PASS 试学与复测、回放评分、匿名汇总及本机草稿（合成数据）")


if __name__ == "__main__":
    main()
