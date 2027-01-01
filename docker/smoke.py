"""Check a running Compose reader, including local scripts and a font."""
import json
import re
import sys
from urllib.parse import quote
from urllib.request import urlopen

port = sys.argv[1] if len(sys.argv) > 1 else '8765'
base = 'http://localhost:' + port
with urlopen('http://127.0.0.1:' + port + '/?probe=1', timeout=10) as response:
    assert response.url == base + '/?probe=1'


def read(path):
    with urlopen(base + path, timeout=10) as response:
        body = response.read()
    assert body, path
    return body


page = read('/').decode()
assert 'Reading Library' in page and 'cdn.jsdelivr.net' not in page
assets = re.findall(r'(?:src|href)="(/vendor/[^"]+)"', page)
assert len(assets) >= 4
for path in assets:
    content = read(path)
    if path.endswith('.css'):
        font = re.search(r'fonts/[\w.-]+\.woff2', content.decode()).group()
        assert read(path.rsplit('/', 1)[0] + '/' + font).startswith(b'wOF2')
for scope, query in [('notes', 'Python'), ('books_short', 'Moffat')]:
    result = json.loads(read(f'/api/search?scope={scope}&q={query}'))
    path = result['hits'][0]['path']
    assert json.loads(read('/api/doc?path=' + quote(path)))['markdown']
print('PASS homepage, offline typesetting, search and book navigation')
