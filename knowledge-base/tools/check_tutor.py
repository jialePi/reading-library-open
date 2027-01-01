"""Offline tutor checks for check_judge.py and an opt-in loopback acceptance test."""
from playwright.sync_api import expect

from project_checks import need


def check_two_models(page, endpoint, models):
    """Use the reader's own discovery and chat UI, with two fixed synthetic questions."""
    need(len(set(models)) == 2 and all(models), "需要两个不同的本机模型标识")
    page.locator(".tutor-open").click()
    modal = page.locator("#tutor")
    modal.locator(".tutor-advanced").evaluate("el => el.open = true")
    modal.locator("#tutor-endpoint").fill(endpoint)
    modal.locator("#tutor-discover").click()
    picker = modal.locator("#tutor-agents")
    expect(picker).to_be_visible(timeout=10000)
    available = picker.locator("option:enabled").evaluate_all("opts => opts.map(o => o.value)")
    need(all(name in available for name in models), "两项都必须出现在可选目录里，未发送问题")
    material = modal.locator("#tutor-context")
    question = modal.locator("#tutor-question")
    samples = [("甲组练习 2,0,5", "零值算一条记录吗？只给一句提示。"),
               ("乙组练习 3,8,8", "怎样检查首次最大值？只给一句提示。")]
    for name, (text, prompt) in zip(models, samples, strict=True):
        picker.select_option(name)
        expect(modal.locator("#tutor-log")).to_be_empty()
        expect(material).to_have_value("")
        expect(question).to_have_value("")
        material.fill(text)
        question.fill(prompt)
        with page.expect_response(lambda r: r.url == endpoint and r.request.method == "POST",
                                  timeout=65000) as response:
            modal.get_by_role("button", name="发送到本机").click()
        reply = response.value
        body = reply.request.post_data_json
        messages = body["messages"]
        need(body["model"] == name and reply.ok and reply.json().get("model") == name,
             "模型标识与请求或回复不符")
        need([m["role"] for m in messages] == ["system", "user"] and
             messages[1]["content"].startswith(f"学习材料：\n{text}\n提问：\n") and
             messages[1]["content"].endswith("\n" + prompt) and
             not any(old in str(messages) for pair in samples if pair[0] != text for old in pair),
             "新助手收到的材料或上下文与本轮不符")
        expect(modal.locator(".assistant")).to_have_count(1)
    modal.locator("#tutor-close").click()


def check_assistant_picker(page):
    """Simulated loopback directory and chat. No real controller credentials or server."""
    endpoint = "http://127.0.0.1:11435/v1/chat/completions"
    directory = "http://127.0.0.1:11435/v1/models"
    calls, lookups = [], []

    def catalog(route):
        lookups.append(route.request)
        route.fulfill(json={"data": [
            {"id": "hint-1", "name": "提问助手", "purpose": "边界提示", "available": True},
            {"id": "review-2", "name": "复核助手", "purpose": "代码检查", "available": True},
            {"id": "old", "available": False},
            {"id": "remote", "local_only": False},
            {"id": "https://example.invalid/model"},
        ]})

    def respond(route):
        calls.append(route.request.post_data_json)
        if len(calls) == 3:
            return route.fulfill(status=503, json={})
        return route.fulfill(json={"model": calls[-1]["model"],
                                   "choices": [{"message": {"content": "先找最短反例。"}}]})

    page.route(directory, catalog)
    page.route(endpoint, respond)
    page.evaluate("() => loadDoc('知识体系补全/算法推演/window.md')")
    page.locator(".tutor-open").click()
    modal = page.locator("#tutor")
    agent = modal.locator("#tutor-agents")
    material = modal.locator("#tutor-context")
    question = modal.locator("#tutor-question")
    status = modal.locator("#tutor-status")
    submit = modal.get_by_role("button", name="发送到本机")
    fallback = modal.locator("#tutor-fallback")
    discover = modal.locator("#tutor-discover")
    ep = modal.locator("#tutor-endpoint")
    modal.locator(".tutor-advanced").evaluate("el => el.open = true")
    need(not lookups and not calls, "不应自动请求模型列表或发送材料")
    for url in ("http://other.invalid/v1/chat/completions",
                "http://user@127.0.0.1/v1/chat/completions", endpoint + "?secret=sample"):
        ep.fill(url)
        discover.click()
        expect(status).to_contain_text("本机回环")
    ep.fill(endpoint)
    discover.click()
    expect(agent).to_be_visible()
    need(len(lookups) == 1 and lookups[0].method == "GET" and not lookups[0].post_data, "发现请求夹带材料")
    expect(agent.locator("option")).to_have_count(5)
    expect(agent.locator("option:disabled")).to_have_count(2)
    expect(agent).to_contain_text("提问助手 · 边界提示 · 可用")
    expect(agent).to_contain_text("复核助手 · 代码检查 · 可用")
    agent.select_option("hint-1")
    page.locator("#tutor-section").select_option(index=1)
    question.fill("私有问题甲")
    submit.click()
    expect(modal.locator(".assistant")).to_have_count(1)
    need(calls[0]["model"] == "hint-1", "提示请求路由错误")

    # Hold one reply across a switch and deliver it after cancellation.
    page.evaluate("""() => {
      const original = window.fetch;
      window.fetch = (url, options) => {
        window.fetch = original;
        window.oldSignal = options.signal;
        return new Promise(resolve => {
          window.late = () => resolve(Response.json({choices:[{message:{content:"过期回复"}}]}));
        });
      };
    }""")
    question.fill("未完成的问题")
    submit.click()
    expect(modal.locator("#tutor-cancel")).to_be_visible()
    agent.select_option("review-2")
    need(page.evaluate("window.oldSignal.aborted"), "切换时没有取消旧请求")
    page.evaluate("window.late()")
    expect(material).to_have_value("")
    expect(question).to_have_value("")
    expect(modal.locator("#tutor-log")).to_be_empty()
    expect(modal.locator('option[value="solution"]')).to_be_disabled()
    material.fill("复核示例乙")
    need(len(calls) == 1, "未经确认已发送")
    submit.click()
    expect(modal.locator(".assistant")).to_have_count(1)
    need(calls[-1]["model"] == "review-2" and len(calls[-1]["messages"]) == 2 and
         "私有问题甲" not in str(calls[-1]) and "复核示例乙" in str(calls[-1]), "历史串到另一助手")
    submit.click()
    expect(status).to_contain_text("未收到有效回复")
    fallback.click()
    expect(status).to_contain_text("本地提示")
    page.evaluate("""() => {
      const original = window.fetch, timer = window.setTimeout;
      window.setTimeout = (fn, ms, ...args) => timer(fn, ms === 60000 ? 5 : ms, ...args);
      window.fetch = (url, options) => {
        window.fetch = original;
        window.setTimeout = timer;
        return new Promise((_, reject) => options.signal.addEventListener("abort", () => reject(Error())));
      };
    }""")
    submit.click()
    expect(status).to_contain_text("超时")
    fallback.click()
    expect(status).to_contain_text("本地提示")
    agent.select_option("hint-1")
    expect(material).to_have_value("")
    expect(modal.locator("#tutor-log")).to_be_empty()
    need(len(calls) == 3, "故障后不应自动转发")
    modal.locator("#tutor-close").click()
    need(page.evaluate("""!/(私有问题甲|复核示例乙|hint-1|review-2)/.test(
         JSON.stringify([localStorage, sessionStorage]))"""), "助手配置或材料被持久化")
    check_two_models(page, endpoint, ["hint-1", "review-2"])
    need(len(calls) == 5, "双助手切换应只新增两次模拟请求")
    page.unroute(endpoint, respond)
    page.unroute(directory, catalog)

    # A controller may publish just one local model and other remote entries.
    # Exercise the default Ollama routes without touching an installed service.
    local_list = "http://127.0.0.1:11434/api/tags"
    local_chat = "http://127.0.0.1:11434/api/chat"
    local_calls = []

    def tags(route):
        need(route.request.method == "GET" and not route.request.post_data, "发现请求携带材料")
        route.fulfill(json={"models": [
            {"name": "local:small"},
            {"name": "outside", "remote_host": "https://example.invalid"},
        ]})

    def chat(route):
        local_calls.append(route.request.post_data_json)
        route.fulfill(json={"message": {"content": "检查两个端点是否都在区间里。"}})

    page.route(local_list, tags)
    page.route(local_chat, chat)
    page.locator(".tutor-open").click()
    modal.locator(".tutor-advanced").evaluate("el => el.open = true")
    expect(ep).to_have_value(local_chat)
    discover.click()
    expect(agent.locator("option")).to_have_count(3)
    expect(agent.locator('[value="outside"]')).to_be_disabled()
    expect(agent).to_contain_text("local:small · 通用辅导 · 状态未确认")
    agent.select_option("local:small")
    expect(material).to_have_value("")
    material.fill("如何选择区间端点？")
    need(not local_calls, "发现或选择助手时已经发送材料")
    submit.click()
    expect(modal.locator(".assistant")).to_have_count(1)
    need(len(local_calls) == 1 and local_calls[0]["model"] == "local:small" and
         "options" in local_calls[0], "未向选定的本机 Ollama 助手发送")
    agent.select_option("")
    expect(ep).to_be_editable()
    expect(modal.locator("#tutor-log")).to_be_empty()
    modal.locator("#tutor-close").click()
    page.unroute(local_list, tags)
    page.unroute(local_chat, chat)


def check_tutor(page, base):
    requests = []
    endpoint = "http://127.0.0.1:11434/api/chat"
    unsafe = '<img src="x" onerror="window.injection=true">'
    failure = None

    def respond(route):
        request = route.request
        requests.append(request.post_data_json)
        if failure == "offline":
            return route.abort()
        if failure == "unavailable":
            return route.fulfill(status=404, json={"error": "model not installed"})
        if failure == "empty":
            return route.fulfill(json={"message": {"content": " "}})
        if failure == "echo":
            return route.fulfill(json={"message": requests[-1]["messages"][-1]})
        return route.fulfill(json={"message": {"role": "assistant", "content": unsafe}})

    page.route(endpoint, respond)
    page.goto(base)
    page.locator(".home-lab").click()
    editor = page.locator("#lab-code")
    panel = page.locator("#lab-coach")
    modal = page.locator("#tutor")
    submit = modal.get_by_role("button", name="发送到本机")
    answers = modal.locator(".assistant")
    status = modal.locator("#tutor-status")
    solution = modal.locator("option[value=solution]")
    source = modal.locator("#tutor-context")
    prompt = modal.locator("#tutor-question")
    model = modal.locator("#tutor-model")
    mode = modal.locator("#tutor-mode")
    for method, value, raw, clue, section in (
        ("first_peak", "3", "8,3,8", "覆盖", "填空与修改"),
        ("summarize", "(1, 5, 5)", "0,5", "次数", "第-2-次-逐项追踪循环"),
    ):
        page.locator(f'[data-method="{method}"]').click()
        editor.fill(f"def {method}(private_marker):\n    return {value}")
        page.locator("#lab-input").fill(raw)
        editor.press("Control+Enter")
        panel.locator(".coach-action").click()
        expect(panel).to_contain_text(clue)
        count = len(requests)
        panel.get_by_text("追问本机助教").click()
        material = source.input_value()
        need(panel.locator("p").first.inner_text() in material and
             ("2, 9, 9" if method == "first_peak" else "10, 0, 25") in material and
             ("并列最高值" if method == "first_peak" else True) and
             raw not in material and "private_marker" not in material, "应只引用讲义示例和提示")
        if method == "first_peak":
            need("并列最高值" in material, "并列错因应附带题目约定")
        expect(solution).to_be_disabled()
        need(len(requests) == count, "用户未发送就联系了模型")
        if method == "first_peak":
            page.set_viewport_size({"width": 375, "height": 365})
            expect(page.locator("#tutor-privacy")).to_be_in_viewport()
            model.fill("example:cloud")
            submit.click()
            expect(status).to_contain_text("云模型")
            expect(status).to_be_in_viewport()
            need(not requests, "不应发送给云模型")
            model.fill("demo:1b")
            source.fill("只讨论并列")
            prompt.fill("一个例子？")
            submit.click()
            expect(answers).to_have_text(unsafe)
            expect(modal.locator("img")).to_have_count(0)
            expect(solution).to_be_enabled()
            need(source.evaluate("el=>el.readOnly && !el.disabled"), "材料应可聚焦和复查")
            first = requests[0]
            need(first["model"] == "demo:1b" and first["stream"] is False, "配置未生效")
            need(all(s not in str(first) for s in ("private_marker", raw, clue)), "包含未选中的材料或作答")
            need("只讨论并列" in str(first) and "一个例子？" in str(first), "材料或问题丢失")
            for choice, label in (("practice", "新练习"), ("hint", "线索"), ("solution", "完整解法")):
                mode.select_option(choice)
                prompt.fill("再试一次")
                submit.click()
                expect(prompt).to_have_value("")
                if choice == "practice":
                    expect(solution).to_be_disabled()
                messages = requests[-1]["messages"]
                need(all(a["role"] != b["role"] for a, b in zip(messages, messages[1:])), "对话角色应交替出现")
                need(str(messages).count("只讨论并列") == 1, "追问时材料丢失或重复")
                need(messages[-2]["content"] == unsafe and label in messages[-1]["content"], "追问上下文异常")
            expect(answers).to_have_count(3)
            expect(modal.get_by_role("group", name="本机助教")).to_have_count(3)
            expect(status).to_contain_text("补充题意")
            page.set_viewport_size({"width": 320, "height": 700})
            need(modal.evaluate("d=>d.scrollWidth<=d.clientWidth+1"), "对话框在窄屏溢出")
            page.set_viewport_size({"width": 1280, "height": 820})
        else:
            for failure in ("unavailable", "offline", "empty"):
                submit.click()
                expect(status).to_contain_text("讲义和提示仍可用")
                expect(solution).to_be_disabled()
                expect(answers).to_have_count(0)
                need(len(requests[-1]["messages"]) == 2, "串入上一轮的问题")
            failure = "echo"
            submit.click()
            expect(status).to_contain_text("只复述了材料")
            expect(solution).to_be_disabled()
            expect(answers).to_have_count(0)
            failure = None
        page.keyboard.press("Escape")
        expect(modal).not_to_be_visible()
        expect(source).to_have_value("")
        expect(panel).to_contain_text(clue)
        panel.get_by_text("回看对应讲义").click()
        expect(page.locator("#" + section)).to_be_in_viewport()
        if method == "first_peak":
            page.go_back()
            editor.wait_for()

    page.locator(".tutor-open").click()
    expect(source).to_have_value(page.locator("#prose h1").first.inner_text())
    page.locator("#tutor-section").select_option(index=1)
    need("## 第 1 次" in source.input_value() and "## 第 2 次" not in source.input_value(), "应只选中一节")
    modal.get_by_text("关闭并清空").click()
    page.locator(".code-tools").first.get_by_text("逐行解释").click()
    expect(mode).to_have_value("explain")
    expect(source).to_have_value(page.locator("#prose pre code").first.text_content()[:3000])
    submit.click()
    expect(answers).to_have_count(1)
    expect(solution).to_be_disabled()
    page.evaluate("loadDoc('知识体系补全/编程第一步/01.md')")
    page.locator(".tutor-open").click()
    page.locator("#tutor-section").select_option(label="输出一条记录")
    need("已省略折叠内容" in source.input_value() and "正确答案是 B" not in source.input_value(),
         "不应该顺带发送折叠的参考答案")
    submit.click()
    expect(answers).to_have_count(1)
    need("正确答案是 B" not in str(requests[-1]) and
         "输出一条记录" not in requests[-1]["messages"][0]["content"], "材料不应成为系统指令")
    page.evaluate("window.dispatchEvent(new PageTransitionEvent('pagehide',{persisted:true}))")
    expect(modal).not_to_be_visible()
    expect(answers).to_have_count(0)
    page.locator(".tutor-open").click()
    submit.click()
    expect(answers).to_have_count(1)
    # Simulate a transport that delivers a late response even after cancellation.
    page.evaluate("""() => {
        window.originalFetch = window.fetch;
        window.fetch = (url, opts) => new Promise(resolve => {
          window.testSignal = opts.signal;
          window.finishTutor = () => resolve(new Response('{"message":{"content":"late"}}'));
        });
    }""")
    submit.click()
    modal.get_by_text("停止生成").click()
    need(page.evaluate("testSignal.aborted"), "停止按钮未取消请求")
    page.evaluate("finishTutor()")
    expect(answers).to_have_text(unsafe)
    submit.click()
    page.evaluate("window.fetch=originalFetch; switchTab('lab')")
    expect(modal).not_to_be_visible()
    need(page.evaluate("testSignal.aborted"), "切换页面未取消请求")
    page.evaluate("finishTutor()")
    expect(answers).to_have_count(0)
    # Spoiler guard in hint mode & chunk-echo check.
    def respond_spoiler(route):
        requests.append(route.request.post_data_json)
        return route.fulfill(json={"message": {"role": "assistant", "content": (
            "def first_peak(raw):\n    nums = [int(x) for x in raw.split(',')]\n"
            "    best = max(nums)\n    return nums.index(best) + 1\n# done"
        )}})

    page.unroute(endpoint, respond)
    page.route(endpoint, respond_spoiler)
    page.evaluate("lessonTutor.open('只看并列位置提示', 'hint')")
    mode.select_option("hint")
    submit.click()
    expect(status).to_contain_text("先看线索")
    expect(solution).to_be_disabled()
    expect(answers).to_have_count(0)
    page.unroute(endpoint, respond_spoiler)

    # Loopback endpoint enforcement + OpenAI-compatible local /v1/chat/completions adapter.
    oai_requests = []
    oai_endpoint = "http://127.0.0.1:11435/v1/chat/completions"

    def respond_oai(route):
        oai_requests.append(route.request.post_data_json)
        return route.fulfill(json={
            "choices": [{"message": {"role": "assistant", "content": "先看左边界和右边界。"}, "finish_reason": "stop"}]
        })

    page.route(oai_endpoint, respond_oai)
    modal.locator(".tutor-advanced summary").click()
    ep_input = modal.locator("#tutor-endpoint")
    for bad_ep in ("https://api.openai.com/v1/chat/completions", "http://192.168.1.9:11434/api/chat"):
        ep_input.fill(bad_ep)
        submit.click()
        expect(status).to_contain_text("仅允许连接本机回环接口")
    need(not oai_requests, "远端或局域网地址不应被请求")
    ep_input.fill(oai_endpoint)
    submit.click()
    expect(answers).to_have_text("先看左边界和右边界。")
    expect(solution).to_be_enabled()
    need(len(oai_requests) == 1 and oai_requests[0]["max_tokens"] == 512, "OpenAI 本机适配异常")
    page.unroute(oai_endpoint, respond_oai)
    modal.get_by_text("关闭并清空").click()
    check_assistant_picker(page)

    # Multi-week (W2 aliasing) and multi-language (P1-c C11) tutor contexts.
    page.route(endpoint, respond)
    page.evaluate("switchTab('lab', true, 'W2')")
    page.locator('[data-method="snapshot"]').click()
    editor.fill("def snapshot(secret_rows):\n    return secret_rows.copy()")
    page.locator("#lab-input").fill("[[4]] * 2")
    editor.press("Control+Enter")
    panel.locator(".coach-action").click()
    panel.get_by_text("追问本机助教").click()
    w2_mat = source.input_value()
    need("共享列表" in w2_mat or "row.copy()" in w2_mat, "W2 助教应携带浅拷贝提示")
    need("secret_rows" not in w2_mat, "W2 助教不应泄露编辑器私有变量名")
    modal.get_by_text("关闭并清空").click()

    page.evaluate("loadDoc('知识体系补全/P1-c.md')")
    page.locator(".code-tools").nth(1).get_by_text("逐行解释").click()
    prev_len = len(requests)
    submit.click()
    expect(answers).to_have_count(1)
    need(len(requests) == prev_len + 1 and "C11" in requests[-1]["messages"][0]["content"],
         "P1-c 讲义助教应使用 C11 角色提示")
    modal.get_by_text("关闭并清空").click()
    page.evaluate("switchTab('lab', true, 'W1')")
    page.locator('[data-method="first_peak"]').click()

    page.unroute(endpoint, respond)
    page.route("**/tutor.js", lambda route: route.fulfill(content_type="text/javascript", body=""))
    page.reload()
    editor.fill("def first_peak(raw): return 3\ndef summarize(raw): return (1, 5, 5)")
    page.locator("#lab-input").fill("8,3,8")
    editor.press("Control+Enter")
    panel.locator(".coach-action").click()
    expect(panel.get_by_text("回看对应讲义")).to_be_visible()
    expect(panel.get_by_text("追问本机助教")).to_have_count(0)
    print("PASS 本机助教模拟接口、防剧透、回环 OpenAI 适配、多语言与两类错因、停用回退、窄屏与清空")


def main():
    """Only the explicit CLI connects to a running reader and local model service."""
    import argparse
    from playwright.sync_api import sync_playwright

    parser = argparse.ArgumentParser(description="用两道虚构题在本机阅读器中核对两次模型请求和回包。")
    parser.add_argument("--models", nargs=2, required=True, metavar=("FIRST", "SECOND"))
    parser.add_argument("--api", choices=("ollama", "openai"), default="ollama")
    parser.add_argument("--port", type=int, default=11434)
    parser.add_argument("--reader-port", type=int, default=8765)
    parser.add_argument("--channel", choices=("msedge", "chrome", "chromium"), default="chromium")
    args = parser.parse_args()
    if args.models[0] == args.models[1] or not all(s.strip() for s in args.models):
        parser.error("请填写两个不同的模型标识")
    if not all(1 <= port <= 65535 for port in (args.reader_port, args.port)):
        parser.error("端口应在 1–65535 范围内")
    base = f"http://localhost:{args.reader_port}/"
    origin = f"http://127.0.0.1:{args.port}"
    catalog, chat = (("/api/tags", "/api/chat") if args.api == "ollama"
                     else ("/v1/models", "/v1/chat/completions"))

    def restrict(route):
        request = route.request
        allowed = ((request.method == "GET" and request.url.startswith(base))
                   or (request.method == "GET" and request.url == origin + catalog)
                   or (request.method == "POST" and request.url == origin + chat))
        if allowed:
            route.continue_()
        else:
            route.abort()

    with sync_playwright() as driver:
        browser = driver.chromium.launch(channel=args.channel)
        context = browser.new_context(service_workers="block")
        context.route("**/*", restrict)
        page = context.new_page()
        page.goto(base)
        page.locator("#content .hero").wait_for()
        page.evaluate("() => loadDoc('知识体系补全/算法推演/window.md')")
        check_two_models(page, origin + chat, args.models)
        context.close()
        browser.close()
    print("PASS 双模型目录、两次请求与回包标识、阅读器上下文隔离。回答质量另行判断。")


if __name__ == "__main__":
    main()
