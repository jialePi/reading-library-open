import json
import re
from pathlib import Path
from urllib.parse import quote

KB=Path(__file__).resolve().parents[1]; LIB=KB.parent
catalog=json.loads((LIB/'catalog-audited.json').read_text())
report=json.loads((LIB/'download-report.json').read_text())
artifacts={}
existing={x['id']:x for x in json.loads((KB/'index'/'catalog.json').read_text())} if (KB/'index'/'catalog.json').exists() else {}
for item in report['results']:
    if item['status']=='downloaded':
        for ident in item['ids']:artifacts.setdefault(ident,[]).append(item)

def domain(item):
    i=item['id']
    if 301<=i<=302:return '区块链协议'
    if 303<=i<=320:return '量化金融与市场机制'
    if 56<=i<=75:
        if i in [56,57,58,70,72]:return '线性代数与数值计算'
        if i in [61,69,71]:return '数学优化'
        if i==75:return '信息论'
        return '概率与统计'
    if i in [43,247,248]:return '系统设计面试'
    if i in [139,290,297]:return 'Shell与开发工具'
    if 266<=i<=268:return '密码学'
    if i in [261,262,269,270,271]:return '逆向分析与内存安全'
    return item['category'].split('、',1)[1]

paths={}; domains={}; records=[]
for item in catalog:
    d=domain(item); title=item['description'].replace('*','').replace('🆓','').strip()
    slug=re.sub(r'[\\/:<>"|?\x00-\x1f]','-',title)
    slug=slug[:105].strip(' .')+f'（书单{item["id"]}）.md'
    path=Path('books')/d/slug; (KB/path).parent.mkdir(parents=True,exist_ok=True)
    paths[item['id']]=str(path); domains.setdefault(d,[]).append(item)
    downloaded=artifacts.get(item['id'],[])
    status='有本地资料，尚未完成逐书知识提炼' if downloaded else '未下载；待补主题学习笔记，不是原书摘要'
    body=f'# {title}\n\n领域：{d}\n\n状态：{status}\n\n## 来源与边界\n\n'
    if downloaded:
        for a in downloaded:
            absolute=(LIB/'artifacts'/a['file']).resolve()
            body+=f'- [{a["name"]}](<{absolute}>)；格式 `{absolute.suffix}`。\n'
        body+='\n文件可检索不表示已经通读。摘录的 PDF 页码为文件物理页码，可能不同于书内页码。\n'
    else:
        body+='未取得该书全文。后续只提供根据主题独立撰写、经来源核实的学习笔记，不推断章节、作者观点或例题。\n'
    body+=f'\n原记录入口：{item.get("legal_access","")}\n\n## 学习笔记\n\n待撰写。此页目前是资料入口，不计入已完成知识笔记。\n'
    # Do not overwrite future handwritten notes.
    if not (KB/path).exists():(KB/path).write_text(body)
    records.append({'id':item['id'],'title':title,'domain':d,'path':str(path),'source_available':bool(downloaded),'note_status':existing.get(item['id'],{}).get('note_status','pending'),'notes':existing.get(item['id'],{}).get('notes',[])})
for d,items in domains.items():
    path=KB/'topics'/d;path.mkdir(parents=True,exist_ok=True)
    text=f'# {d}\n\n这里只收录本领域资料。跨领域关联必须在概念笔记中解释原因，不能仅凭同词或同属计算机而合并。\n\n## 书籍与资料\n\n'
    text+='\n'.join(f'- [{x["description"].replace("*","")}](../../{quote(paths[x["id"]])})' for x in items)
    (path/'资料入口.md').write_text(text+'\n')
(KB/'index'/'catalog.json').write_text(json.dumps(records,ensure_ascii=False,indent=2))
index='# 知识库\n\n## 当前建设状态\n\n已建立330项资料入口，正文全文索引与概念笔记正在建设。资料入口不是书籍摘要；索引覆盖不等于知识提炼完成。\n\n## 独立领域\n\n'
index+='\n'.join(f'- [{d}](topics/{quote(d)}/资料入口.md)：{len(items)}项' for d,items in domains.items())
index+='\n\n## 阅读规则\n\n- 原始材料保留在上一级 artifacts；不会混合成一本大书。\n- 源自正文的笔记写明物理页码或压缩包成员路径。\n- 未下载书籍只写主题学习笔记，不冒充原书内容。\n- 不把相同词语自动视为概念关系，例如程序不变式与不变子空间分别建页。\n- 金融内容是学习材料，不构成投资建议；安全实验限定自有或获授权环境。\n\n## 检索\n\n运行 `python3 tools/search.py "dynamic programming"`。使用英文术语检索英文正文；中文主题笔记通过编辑器搜索。公式和图片须回到原始页核验。\n'
(KB/'README.md').write_text(index)
print(f'{len(records)} entries across {len(domains)} separate domains')

if len(records)!=330:raise SystemExit('Incomplete catalog')
