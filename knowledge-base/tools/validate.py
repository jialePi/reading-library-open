"""Integrity checks, not a claim of complete semantic knowledge coverage."""
import json
import re
import sqlite3
from pathlib import Path
from urllib.parse import unquote

KB=Path(__file__).resolve().parents[1]
catalog=json.loads((KB/'index/catalog.json').read_text())
registry=json.loads((KB/'index/notes.json').read_text())
assert {x['id'] for x in catalog}==set(range(1,331))
assert len(catalog)==330
assert len({x['path'] for x in catalog})==330
for entry in catalog:
    assert (KB/entry['path']).is_file()
    for note in entry.get('notes',[]):assert any(x['path']==note for x in registry)
for note in registry:
    body=(KB/note['path']).read_text()
    assert len(body)>500 and '待撰写' not in body
    assert note['coverage']=='partial_topic'
broken=[]
for page in KB.rglob('*.md'):
    for target in re.findall(r'\]\((<[^>]+>|[^\n]*?)\)',page.read_text()):
        target=target.strip('<>')
        if target.startswith(('https:','http:','#')):continue
        target=unquote(target.split('#',1)[0])
        if not (page.parent/target).exists():broken.append((str(page.relative_to(KB)),target))
assert not broken,broken[:20]
db=sqlite3.connect(KB/'index/sources.sqlite')
assert db.execute('pragma integrity_check').fetchone()[0]=='ok'
for term in ['invariant','"least squares"','"conditional probability"','"convex function"']:
    assert db.execute('select count(*) from chunks where chunks match ?',(term,)).fetchone()[0]>0
for path in db.execute('select path from artifacts'):
    assert Path(path[0]).is_file()
topic_md_files=sum(1 for _ in (KB/'topics').rglob('*.md'))
print(json.dumps({'catalog':len(catalog),'notes':len(registry),'topic_md_files':topic_md_files,'broken_links':len(broken),'database':'ok','semantic_completeness':'not_asserted'}))
