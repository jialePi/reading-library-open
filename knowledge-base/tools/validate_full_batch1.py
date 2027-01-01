"""Run the actual Markdown examples. Invalid build variants are never executed."""
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path

KB = Path(__file__).resolve().parents[1]
TOP = KB / 'topics/C 语言与底层编程'
NAMES = ['构建阶段与错误定位', '整数提升与混合比较', 'Moffat-抽象接口与表示不变量-双语', '回调类型与比较契约', '宏展开与单次求值']
REPORT = {'scope': 'Five units; local C11 compiler, actual note code and build diagnostics. No intentional UB executed.', 'commands': [], 'files': {}}

def run(args, cwd, success=True, output=None):
    r = subprocess.run(args, cwd=cwd, text=True, capture_output=True)
    REPORT['commands'].append({'argv': args, 'returncode': r.returncode, 'stdout': r.stdout[:2000], 'stderr': r.stderr[:3000], 'expected_success': success})
    assert (r.returncode == 0) == success, (args, r.stderr)
    if output is not None:
        assert r.stdout == output, (args, r.stdout, output)
    return r

FLAGS = ['-std=c11', '-Wall', '-Wextra', '-Werror', '-pedantic']
SAN = ['-fsanitize=address,undefined', '-fno-omit-frame-pointer']
with tempfile.TemporaryDirectory(prefix='library-batch1-') as tmp:
    wd = Path(tmp)
    REPORT['compiler'] = run(['cc', '--version'], wd).stdout
    expected = ['integer conversions: ok\n', '', 'callback ordering: ok\n', 'macro evaluation: ok\n']
    for name, out in zip(NAMES[1:], expected):
        note = TOP / (name + '.md')
        blocks = re.findall(r'```c\n(.*?)```', note.read_text(), re.S)
        assert len(blocks) == 1
        (wd / 'test.c').write_text(blocks[0])
        run(['cc', *FLAGS, *SAN, 'test.c', '-o', 'test'], wd)
        run([str(wd / 'test')], wd, output=out)
        if name == '宏展开与单次求值':
            variant = blocks[0].replace('int i = 2;', 'int i = 12;').replace('m == 3 && i == 4', 'm == 10 && i == 13').replace('i = 2;', 'i = 12;').replace('f == 2 && i == 3', 'f == 10 && i == 13')
            (wd / 'test.c').write_text(variant)
            run(['cc', *FLAGS, *SAN, 'test.c', '-o', 'test'], wd)
            run([str(wd / 'test')], wd, output=out)
    module = TOP / '模块声明定义与接口契约-双语.md'
    blocks = re.findall(r'```c\n(.*?)```', module.read_text(), re.S)
    assert len(blocks) == 3
    for name, body in zip(['bounded.h', 'bounded.c', 'main.c'], blocks):
        (wd / name).write_text(body)
    run(['cc', '-E', 'main.c', '-o', 'main.i'], wd)
    run(['cc', *FLAGS, '-fsyntax-only', 'main.c'], wd)
    for name in ['main', 'bounded']:
        run(['cc', *FLAGS, '-c', name + '.c', '-o', name + '.o'], wd)
    run(['cc', 'main.o', '-o', 'missing-test'], wd, success=False)
    run(['cc', 'main.o', 'bounded.o', '-o', 'bounded-test'], wd)
    run([str(wd / 'bounded-test')], wd, output='')
    run(['cc', *FLAGS, *SAN, 'main.c', 'bounded.c', '-o', 'bounded-safe'], wd)
    run([str(wd / 'bounded-safe')], wd, output='')
    (wd / 'missing.c').write_text(blocks[1].replace('"bounded.h"', '"deliberately-missing.h"'))
    run(['cc', '-E', 'missing.c', '-o', 'missing.i'], wd, success=False)
    (wd / 'syntax.c').write_text(blocks[1].replace('*value += increment;', '*value += increment'))
    run(['cc', *FLAGS, '-fsyntax-only', 'syntax.c'], wd, success=False)
    REPORT['reused_module_sha256'] = hashlib.sha256(module.read_bytes()).hexdigest()

for name in NAMES:
    note = TOP / (name + '.md')
    text = note.read_text()
    for target in re.findall(r'\]\(([^)]+)\)', text):
        if not target.startswith(('https:', 'http:')):
            assert (note.parent / target.split('#')[0]).exists(), target
    REPORT['files'][str(note.relative_to(KB))] = hashlib.sha256(note.read_bytes()).hexdigest()
REPORT['automated_status'] = 'passed'
REPORT['limits'] = ['No proof of all C implementations or compiler diagnostic wording.', 'Sanitizers cover executions only.', 'Content and source review are recorded separately; this script cannot certify them.']
(KB / 'index/full-library-batch1-checks.json').write_text(json.dumps(REPORT, ensure_ascii=False, indent=2) + '\n')
print('PASS: actual four standalone examples, macro alternate branch, reused module, three expected build failures and local links.')
