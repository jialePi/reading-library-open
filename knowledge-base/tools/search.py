"""Usage: python3 search.py 'ownership' [--limit 8]. Local FTS query syntax."""
import argparse
import sqlite3
from pathlib import Path

parser=argparse.ArgumentParser()
parser.add_argument('query');parser.add_argument('--limit',type=int,default=8)
parser.add_argument('--source', help='Literal substring of the source title')
args=parser.parse_args()
if args.limit < 1 or args.limit > 100:
    parser.error('--limit must be between 1 and 100')
db=sqlite3.connect(Path(__file__).resolve().parents[1]/'index'/'sources.sqlite')
query='''SELECT a.title,c.locator,snippet(chunks,2,'[',']','…',45),a.path
FROM chunks c JOIN artifacts a ON a.id=c.artifact_id
WHERE chunks MATCH ? AND (? IS NULL OR instr(lower(a.title),lower(?)) > 0)
ORDER BY rank LIMIT ?'''
try:
    rows=db.execute(query,(args.query,args.source,args.source,args.limit)).fetchall()
except sqlite3.OperationalError as exc:
    parser.error(f'Unable to search: {exc}')
if not rows:
    print('No matching text found. This does not prove the topic is absent from unindexed images or files.')
for title,locator,snippet,path in rows:
    print(f'\n{title}\n{locator}\n{snippet}\nSource: {path}')
