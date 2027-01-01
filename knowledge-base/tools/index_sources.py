"""Local, source-addressable text index. Never executes archive contents."""
import hashlib
import html
import json
import re
import sqlite3
import subprocess
import tempfile
import tarfile
import zipfile
from pathlib import Path
from html.parser import HTMLParser

KB = Path(__file__).resolve().parents[1]
LIB = KB.parent

class TextOnly(HTMLParser):
    def __init__(self):
        super().__init__(); self.parts = []; self.hidden = 0
    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style'): self.hidden += 1
        if tag in ('p', 'div', 'br', 'h1', 'h2', 'h3', 'li'): self.parts.append('\n')
    def handle_endtag(self, tag):
        if tag in ('script', 'style'): self.hidden = max(0, self.hidden - 1)
    def handle_data(self, data):
        if not self.hidden: self.parts.append(data)

def pdf_pages(path):
    result = subprocess.run(['pdftotext', '-layout', str(path), '-'], capture_output=True, timeout=180)
    if result.returncode: raise RuntimeError(result.stderr.decode(errors='replace')[:300])
    return result.stdout.decode('utf-8', errors='replace').split('\f')

def build():
    report = json.loads((LIB/'download-report.json').read_text())
    staging = KB/'index'/'sources.building.sqlite'
    db = sqlite3.connect(staging)
    db.executescript('DROP TABLE IF EXISTS chunks; DROP TABLE IF EXISTS artifacts; '
        'CREATE TABLE artifacts(id INTEGER PRIMARY KEY, title TEXT, path TEXT, catalog_ids TEXT, sha256 TEXT, status TEXT); '
        'CREATE VIRTUAL TABLE chunks USING fts5(artifact_id UNINDEXED, locator UNINDEXED, text, tokenize="unicode61");')
    outcomes = []
    for aid, item in enumerate(report['results'], 1):
        if item['status'] != 'downloaded': continue
        path = LIB/'artifacts'/item['file']; count = 0; warnings = []
        assert hashlib.sha256(path.read_bytes()).hexdigest() == item['sha256']
        db.execute('INSERT INTO artifacts VALUES(?,?,?,?,?,?)', (aid,item['name'],str(path),json.dumps(item['ids']),item['sha256'],'processing'))
        def insert(locator, text):
            nonlocal count
            if len(text.strip()) < 80: return
            # Bound individual retrieval units; preserve page/member provenance.
            for pos in range(0, len(text), 12000):
                part=text[pos:pos+12000]
                if part.strip():
                    db.execute('INSERT INTO chunks VALUES(?,?,?)',(aid,locator+f'; chars {pos}-{pos+len(part)}',part));count+=1
        def ingest_member(name, blob):
            ext=Path(name).suffix.lower()
            try:
                if ext=='.pdf':
                    if not blob.startswith(b'%PDF-'):
                        warnings.append(f'{name}: PDF suffix but invalid signature; skipped')
                        return
                    with tempfile.NamedTemporaryFile(suffix='.pdf') as tmp:
                        tmp.write(blob);tmp.flush()
                        for n,page in enumerate(pdf_pages(tmp.name),1):insert(f'{name} / PDF page {n}',page)
                else:
                    body=blob.decode('utf-8',errors='replace')
                    if ext in ('.html','.htm','.xhtml'):
                        parser=TextOnly();parser.feed(body);body=''.join(parser.parts)
                    insert(name,body)
            except Exception as exc:
                warnings.append(f'{name}: {exc}')
        text_extensions=('.md','.txt','.rst','.adoc','.asc','.asciidoc','.html','.htm','.xhtml','.pdf','.v')
        try:
            if path.suffix == '.pdf':
                for n, page in enumerate(pdf_pages(path), 1): insert(f'PDF page {n}',page)
            elif zipfile.is_zipfile(path):
                with zipfile.ZipFile(path) as archive:
                    for member in archive.infolist():
                        ext=Path(member.filename).suffix.lower()
                        if member.is_dir() or member.file_size>30_000_000: continue
                        if ext not in text_extensions:continue
                        ingest_member(member.filename,archive.read(member))
            elif tarfile.is_tarfile(path):
                with tarfile.open(path,'r:*') as archive:
                    for member in archive:
                        if not member.isfile() or member.size>30_000_000:continue
                        if Path(member.name).suffix.lower() not in text_extensions:continue
                        handle=archive.extractfile(member)
                        if handle is not None:
                            with handle:ingest_member(member.name,handle.read())
            else:
                warnings.append('Archive format not yet indexed; original retained.')
        except Exception as exc: warnings.append(str(exc))
        status=('partial_index' if warnings else 'indexed') if count else 'no_text_index'
        db.execute('UPDATE artifacts SET status=? WHERE id=?',(status,aid));db.commit()
        outcomes.append({'file':item['file'],'chunks':count,'warnings':warnings,'status':status})
        print(f'{len(outcomes)}: {count} chunks / {item["name"]}',flush=True)
    db.close()
    staging.replace(KB/'index'/'sources.sqlite')
    (KB/'index'/'extraction-report.json').write_text(json.dumps(outcomes,ensure_ascii=False,indent=2))

if __name__=='__main__': build()
