"use strict";
// Optional browser regression test. Use a local reader with synthetic progress.
const {strict: assert} = require("node:assert");
const {chromium} = require("playwright");
const base = process.argv[2];
assert(/^http:\/\/localhost:\d+\/$/.test(base), "Pass the reader's http://localhost:PORT/ URL");
const errors = [];
async function fresh(browser, width = 1340) {
  const page = await browser.newPage({viewport:{width,height:860},serviceWorkers:"block"});
  page.setDefaultTimeout(8000);
  page.on("pageerror",e => {errors.push(e.message);console.error(e.message);});
  await page.route("**/*",r => r.request().url().startsWith(base) ? r.continue() : r.abort());
  return page;
}

async function search(browser, books, fail, leave) {
  const p = await fresh(browser);
  let release;
  const ready = new Promise(resolve => {release=resolve;});
  let attempts = 0;
  await p.route("**/api/tree",async r => {
    await ready;
    if (fail && !attempts++) return r.fulfill({status:503});
    const response = await r.fetch();
    const data = await response.json();
    await r.fulfill({response,json:{...data,book_search:books}});
  });
  await p.goto(base);
  if (books) await p.keyboard.press("Control+k");
  else await p.locator(".find").click();
  await p.fill("#q","滑动窗口");
  await p.press("#q","Enter");
  if (leave) await p.locator("button[data-nav=map]").click();
  release();
  if (fail) await p.getByRole("button",{name:"重试加载"}).click();
  if (leave) {
    await p.waitForSelector(".kg-map");
    assert.equal(await p.locator("#q").count(),0);
  } else {
    await p.waitForSelector("#search-results .hit");
    assert.equal(await p.inputValue("#q"),"滑动窗口");
    assert(await p.evaluate(()=>document.activeElement.id==="q"));
    assert.equal(await p.locator('#scope [value=books]').count(), Number(books));
    const req = p.waitForRequest(r => r.url().includes("api/search?scope=answers"));
    await p.selectOption("#scope","answers");
    await req;
  }
  await p.close();
}
async function roadmap(browser,width) {
  const p = await fresh(browser,width);
  await p.goto(base);
  await p.waitForSelector("#prose h1");
  await p.getByRole("button",{name:"查看课程地图",exact:true}).click();
  await p.locator(".kg-map select").selectOption("M02");
  await p.locator(".road-entry").first().press("Enter");
  await p.waitForSelector("#road-scan");
  const supported=await p.evaluate(()=>algorithmModels.map(model=>model.id));
  for (const [topic,trace,name] of [["stack","stack","单调栈"],["backtrack","backtrack","回溯"],["scan","prefix","前缀和"]]) {
    if (!supported.includes(trace)) continue;
    await p.locator("#road-"+topic).press("Enter");
    await p.getByRole("button",{name:"推演"+name,exact:true}).press("Enter");
    await p.waitForSelector('.alg-studio[data-topic="'+trace+'"]');
    await p.locator(".alg-seek").press("End");
    await p.getByRole("button",{name:"返回原专题"}).press("Enter");
    await p.waitForSelector("#road-"+topic);
    assert.equal(await p.evaluate(()=>history.state.road.topic),topic);
  }
  const topics = await p.evaluate(()=>algorithmRoadmap.topics);
  const q = await p.evaluate(()=>window.hot100);
  assert.equal(new Set(q.map(v=>v[0])).size,100);
  assert.equal(new Set(q.map(v=>v[1])).size,q.length);
  const seen=new Set([null]);
  for (const t of topics) {
    assert(!seen.has(t.id) && seen.has(t.before));
    seen.add(t.id);
    assert(q.some(row=>row.slice(3).includes(t.name)));
    for (const path of ["answers","知识体系补全"]) {
      const res=await p.request.get(base+"api/doc",{params:{path:path+"/算法推演/"+t.path+".md"}});
      assert(res.ok(),t.path);
      if (path!=="answers") assert((await res.json()).markdown.includes('id="practice"'));
    }
  }
  const extra = await p.evaluate(() => algorithmRoadmap.extra);
  assert.equal(extra.length,12);
  assert.deepEqual(new Set(q.flatMap(row=>row.slice(3))),new Set([...topics,...extra].map(t=>t.name)));
  for (const t of extra) {
    assert(!seen.has(t.id) && seen.has(t.before));
    seen.add(t.id);
    const res=await p.request.get(base+"api/doc",{params:{path:t.reading}});
    assert(res.ok(),t.reading);
    assert((await res.json()).markdown.length>100,t.reading);
  }
  if (process.env.CAPTURE) await p.screenshot({path:process.env.CAPTURE+"/road-"+width+".png"});
  await p.fill("#road-input","0,3");
  await p.press("#road-input","Enter");
  await p.press("#road-input","Enter");
  assert.match(await p.locator(".road-title").first().innerText(),/1 \/ 3/);
  await p.locator("#road-pair").press("Enter");
  await p.locator(".road-quiz button").last().click();
  await p.fill("#road-input","1,3");
  await p.press("#road-input","Enter");
  assert.match(await p.locator(".road-title").first().innerText(),/1 \/ 3/);
  const query=p.getByLabel("反查题目");
  await query.fill("283");
  assert.equal(await p.locator(".road-problem").count(),1);
  await p.locator(".road-problem input").check();
  assert.match(await p.locator(".road-index .road-title").innerText(),/1 \/ 1/);
  await p.locator(".road-tags button").filter({hasText:"数组遍历"}).click();
  assert.equal(await query.inputValue(),"283");
  await p.getByLabel("未完成").check();
  await p.getByText("清除筛选").click();
  assert.equal(await p.locator(".road-problem").count(),100);
  await p.locator("#road-window").press("Enter");
  await p.getByLabel("难度",{exact:true}).selectOption("中等");
  for (const name of ["独立题","参考解","逐步推演"]) {
    await p.locator(".road-tools button").filter({hasText:name}).press("Enter");
    await p.waitForSelector(name==="逐步推演"?".alg-page":"#prose h1");
    if (name==="独立题") assert.equal(await p.evaluate(()=>history.state.fragment),"practice");
    const back = p.getByRole("button",{name:"返回专题路线"});
    await back.waitFor({state:"attached"});
    if (await back.isVisible()) await back.press("Enter"); else await p.goBack();
    await p.waitForSelector('#road-window[aria-current="step"]');
    assert.equal(await p.getByLabel("难度",{exact:true}).inputValue(),"中等");
  }
  assert(await p.evaluate(()=>document.querySelector("main").scrollWidth<=document.querySelector("main").clientWidth+1));
  await p.getByLabel("难度",{exact:true}).selectOption("");
  await query.fill("1");
  await p.locator(".road-tags button").filter({hasText:"哈希"}).first().click();
  await p.waitForSelector('#road-hash[aria-current="step"]');
  assert.equal(await query.inputValue(),"1");
  await p.fill("#road-input","1");
  await p.press("#road-input","Enter");
  await p.getByLabel("只看尚未独立通过的选修").check();
  assert(await p.locator("#road-hash").isHidden());
  await p.getByLabel("只看尚未独立通过的选修").uncheck();
  for (const t of extra) {
    await p.locator("#road-"+t.id).press("Enter");
    await p.getByRole("button",{name:"读讲义与练习"}).press("Enter");
    await p.waitForSelector("#prose h1");
    assert.equal(await p.evaluate(()=>currentPath),t.reading);
    await p.goBack();
    await p.waitForSelector("#road-"+t.id+'[aria-current="step"]');
  }
  await p.close();
}
async function answers(browser,task,mode) {
  const p=await fresh(browser);
  await p.goto(base);
  await p.waitForSelector("#prose h1");
  await p.evaluate(()=>loadDoc("answers/study_minutes.md",false,"填空与修改"));
  const menu=p.getByLabel("本页目录",{exact:true});
  if(mode==="menu") await menu.selectOption("独立任务与迁移题");
  if(mode==="next") {
    await menu.selectOption("四道自测");
    await p.locator(".doc-nav button").last().click();
  }
  if(mode==="prev") {
    await menu.selectOption("文件任务自测");
    await p.locator(".doc-nav button").first().click();
  }
  await p.evaluate(task => dispatchEvent(new CustomEvent("lab-attempt",{detail:{task,mode:"test",passed:true}})),task);
  if(mode==="after") await menu.selectOption("独立任务与迁移题");
  await p.locator("[data-nav=insights]").click();
  await p.waitForSelector(".insights");
  assert((await p.locator(".insights").innerText()).includes((mode==="after"?"1":"0")+" / 1 题次"),task+" "+mode);
  await p.close();
}
async function historyCheck(browser) {
  const p=await fresh(browser);
  await p.goto(base);
  await p.waitForSelector("#prose h1");
  const first = p.locator("#search-results .hit").first();
  const submit = async (q,scope) => {
    await p.fill("#q",q);
    await p.selectOption("#scope",scope);
    await p.press("#q","Enter");
    await first.waitFor();
  };
  await p.locator(".find").click();
  await submit("#8","books_short");
  const title=await first.locator(".hit-title").innerText();
  await first.locator("button").click();
  await p.waitForSelector("#prose h1");
  await p.locator(".find").click();
  await submit("W1","notes");
  const next=await first.locator(".hit-title").innerText();
  await p.goBack();
  await p.waitForSelector("#prose h1");
  await p.goBack();
  await first.waitFor();
  assert.equal(await p.inputValue("#scope"),"books_short");
  assert.equal(await p.inputValue("#q"),"#8");
  assert.equal(await first.locator(".hit-title").innerText(),title);
  assert(await p.evaluate(()=>document.activeElement.matches("[data-note]")));
  await p.goForward();
  await p.waitForSelector("#prose h1");
  await p.goForward();
  await first.waitFor();
  assert.equal(await p.inputValue("#scope"),"notes");
  assert.equal(await p.inputValue("#q"),"W1");
  assert.equal(await first.locator(".hit-title").innerText(),next);
  await p.fill("#q","missing-rl-7730712");
  await p.press("#q","Enter");
  await p.getByText("没有结果",{exact:false}).first().waitFor();
  assert.equal(p.url(),base);
  await p.close();
}

async function offline(browser) {
  const p=await browser.newPage();
  p.setDefaultTimeout(15000);
  p.on("pageerror",e=>errors.push(e.message));
  await p.goto(base);
  await p.waitForFunction(()=>navigator.serviceWorker.controller !== null,null,{timeout:60000});
  await p.context().setOffline(true);
  await p.reload();
  await p.getByRole("button",{name:"查看课程地图",exact:true}).click();
  await p.locator(".kg-map select").selectOption("M02");
  await p.locator(".road-entry").first().click();
  await p.getByLabel("反查题目").fill("283");
  await p.waitForSelector(".road-problem");
  assert.equal(await p.locator(".road-problem").count(),1);
  await p.getByText("独立题",{exact:true}).click();
  await p.waitForSelector("#prose h1");
  assert.match(await p.locator("#prose h1").innerText(),/数组遍历/);
  await p.evaluate(()=>loadDoc("项目交付.md"));
  await p.waitForSelector("#prose h1");
  assert.match(await p.locator("#prose h1").innerText(),/周五交什么/);
  await p.close();
}

async function navigation(browser) {
  const p=await fresh(browser);
  await p.goto(base);
  await p.waitForSelector("#prose h1");
  for (const path of ["README.md","零基础前四周学习路线.md"]) {
    for (const [label,doc,anchor] of [["拆分自测（第 3 讲）","知识体系补全/编程第一步/03.md","独立题"],
        ["W1 统计器验收","topics/Python 与数据科学/从输入到可验证的小程序.md","第-3-次-独立验收"]]) {
      await p.evaluate(path=>loadDoc(path,false,path==="README.md" ? "今天学什么" : ""),path);
      await p.locator("#prose a").filter({hasText:label}).first().click();
      await p.locator("#prose [id='"+anchor+"']").waitFor({state:"attached"});
      assert.deepEqual(await p.evaluate(()=>[currentPath,currentFragment]),[doc,anchor]);
    }
  }
  await p.close();
}
(async () => {
  const browser=await chromium.launch({executablePath:process.env.BROWSER_PATH});
  try {
    for(const width of [1340,375]) {await roadmap(browser,width);console.log("PASS M02",width);}
    await navigation(browser);console.log("PASS navigation");
    for(const args of [[false,false,false],[true,false,false],[true,true,false],[false,false,true]]) await search(browser,...args);
    console.log("PASS search");
    await historyCheck(browser);console.log("PASS search history");
    for(const mode of ["menu","next","prev","after"]) for(const task of ["summarize","first_peak"]) await answers(browser,task,mode);
    console.log("PASS answer routes");
    await offline(browser);console.log("PASS offline assets and learning path");
    assert.deepEqual(errors,[]);
    console.log("PASS independent W1");
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
