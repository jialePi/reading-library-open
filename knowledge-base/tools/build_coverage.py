"""Report actual note coverage without treating shared primers as book summaries."""
import json
from collections import defaultdict
from pathlib import Path
from urllib.parse import quote

root=Path(__file__).resolve().parents[1]
entries=json.loads((root/'index/catalog.json').read_text())
notes=json.loads((root/'index/notes.json').read_text())
groups=defaultdict(list)
for entry in entries:groups[entry['domain']].append(entry)
lines=['# 知识库覆盖与后续工作','',
       '本页区分资料存在、主题笔记关联与整书提炼。共享一篇入门笔记不表示对应教材已经读完；目前没有任何条目被审定为整书提炼完成。','',
       '## 各领域覆盖','',
       '|领域|资料条目|有关联主题笔记|尚无关联笔记|本领域笔记文件|',
       '|---|---:|---:|---:|---:|']
for domain,items in groups.items():
    partial=sum(bool(x.get('notes')) for x in items)
    own=sum(Path(x['path']).parent.name==domain for x in notes)
    lines.append(f'|{domain}|{len(items)}|{partial}|{len(items)-partial}|{own}|')
lines+=['','## 当前优先补充的空白领域','']
for domain,items in groups.items():
    own=sum(Path(x['path']).parent.name==domain for x in notes)
    if not own:lines.append(f'- {domain}：尚无本领域实质笔记；先选核心问题，核对来源并编写例子、自测与边界。')
lines+=['','## 尚无主题笔记的资料','']
for item in entries:
    if not item.get('notes'):
        source='有本地资料，需从正文提炼' if item['source_available'] else '未下载，需独立编写主题学习内容'
        lines.append(f'- [{item["title"]}]({quote(item["path"])})：{source}。')
lines+=['','## 不属于完成证据的指标','',
        '- 全文检索片段数不等于知识条目数，也不代表已核对所有公式与图片。',
        '- 资料入口数量不等于已完成书籍摘要数量。',
        '- 链接和数据库校验通过，只证明结构可用，不证明解释正确或主题齐全。',
        '- 相同概念可供多本书学习，但需保留来源归属、版本和各书尚未覆盖的主题。','']
(root/'覆盖与后续工作.md').write_text('\n'.join(lines))
print('Coverage report generated:',len(groups),'domains;',sum(not x.get('notes') for x in entries),'uncovered entries')
