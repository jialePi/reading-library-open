"""Incremental batch 2 checks; records only actually completed unit tests."""
import hashlib
import itertools
import json
import re
import subprocess
import tempfile
from pathlib import Path

KB = Path(__file__).resolve().parents[1]
report_path = KB / 'index/full-library-batch2-checks.json'
report = json.loads(report_path.read_text()) if report_path.exists() else {'batch': 2, 'units': {}}
report['status'] = 'partial'

def unchanged(key, path):
    prior = report['units'].get(key, {})
    return prior.get('status') == 'passed' and prior.get('sha256') == hashlib.sha256((KB / path).read_bytes()).hexdigest()

def load(path):
    note = KB / path
    blocks = re.findall(r'```python\n(.*?)```', note.read_text(), re.S)
    assert len(blocks) == 1
    env = {}
    exec(compile(blocks[0], str(note), 'exec'), env)
    return env, hashlib.sha256(note.read_bytes()).hexdigest()

path = 'topics/C 语言与底层编程/Extreme-C-二进制编码与内存布局-双语.md'
if not unchanged('C-REPRESENTATION', path):
    env, digest = load(path)
    for data in [b'', b'\x00', b'\x00\x00\x00']:
        try:
            env['decode_u16'](data)
        except ValueError:
            pass
        else:
            raise AssertionError('invalid width accepted')
    for value in [1.5, '12', None]:
        try:
            env['encode_u16'](value)
        except ValueError:
            pass
        else:
            raise AssertionError('invalid encode type accepted')
    assert env['encode_u16'](0) == b'\x00\x00'
    assert env['encode_u16'](65535) == b'\xff\xff'
    report['units']['C-REPRESENTATION'] = {'path': path, 'sha256': digest, 'status': 'passed', 'checks': 'Actual note: all65536 round trips and known0x1234 vector; extra0/65535 vectors,3 bad widths,3 bad encode types.', 'limit': 'Python value/byte model only; no C ABI or actual network behavior tested.'}

path = 'topics/数据结构与算法基础/二分边界与重复元素.md'
if not unchanged('ALG-BINARY', path):
    env, digest = load(path)
    cases = 0
    for n in range(7):
        for a in itertools.combinations_with_replacement(range(4), n):
            for x in range(-1, 5):
                got = env['lower_bound'](a, x)
                expected = next((i for i, v in enumerate(a) if v >= x), len(a))
                assert got == expected, (a, x, got, expected)
                assert all(v < x for v in a[:got])
                assert all(v >= x for v in a[got:])
                cases += 1
    report['units']['ALG-BINARY'] = {'path': path, 'sha256': digest, 'status': 'passed', 'cases': cases, 'checks': 'All nondecreasing arrays of length0..6 over0..3; queries-1..4; linear oracle and both boundary postconditions.', 'limit': 'Finite Python tests supplement the written invariant/termination proof; no fixed-width overflow execution.'}

path = 'topics/数据结构与算法基础/堆序与优先队列更新.md'
if not unchanged('ALG-HEAP', path):
    env, digest = load(path)
    def invariant(h):
        return all(h[(i-1)//2] <= h[i] for i in range(1, len(h)))
    cases = 0
    for n in range(7):
        for values in itertools.product(range(3), repeat=n):
            for mode in ['heapify', 'push']:
                h = list(values) if mode == 'heapify' else []
                if mode == 'heapify':
                    env['heapify'](h)
                else:
                    for value in values:
                        env['push'](h, value)
                        assert invariant(h)
                assert invariant(h)
                out = []
                while h:
                    out.append(env['pop'](h))
                    assert invariant(h)
                assert out == sorted(values)
                cases += 1
    try:
        env['pop']([])
    except IndexError:
        pass
    else:
        raise AssertionError('empty pop accepted')
    report['units']['ALG-HEAP'] = {'path': path, 'sha256': digest, 'status': 'passed', 'cases': cases, 'checks': 'Both construction modes, invariant after changes, sorted oracle, empty failure.', 'limit': 'No performance or mutable-key implementation claim.'}

path = 'topics/数据结构与算法基础/散列冲突与删除标记.md'
if not unchanged('ALG-HASH', path):
    env, digest = load(path)
    operations = list(itertools.product(['add', 'discard', 'contains'], [0, 3, 6]))
    cases = 0
    for trace in itertools.product(operations, repeat=4):
        table, oracle = env['ProbeSet'](3), set()
        for op, key in trace:
            expected = key not in oracle if op == 'add' else key in oracle
            assert getattr(table, op)(key) == expected
            if op == 'add': oracle.add(key)
            if op == 'discard': oracle.discard(key)
            assert all(table.contains(k) == (k in oracle) for k in [0, 3, 6, 9])
        cases += 1
    t = env['ProbeSet'](2)
    assert t.add(-1) and t.add(1)
    try:
        t.add(3)
    except OverflowError:
        pass
    else:
        raise AssertionError('full table accepted new key')
    assert t.discard(-1) and t.discard(1)
    assert not t.contains(3) and t.add(3)
    report['units']['ALG-HASH'] = {'path': path, 'sha256': digest, 'status': 'passed', 'cases': cases, 'checks': 'Collision-heavy four-operation traces versus set; full-table failure, negative key wraparound, all tombstones reused.', 'limit': 'Fixed-capacity correctness, not hashing distribution or expected complexity.'}

path = 'topics/C 语言与底层编程/CERT-C-输入语法与范围校验-双语.md'
if not unchanged('C-STREAM-PARSE', path):
    note = KB / path
    blocks = re.findall(r'```c\n(.*?)```', note.read_text(), re.S)
    assert len(blocks) == 2
    flags = ['-std=c11', '-Wall', '-Wextra', '-Werror', '-pedantic', '-fsanitize=address,undefined', '-fno-omit-frame-pointer']
    commands = []
    with tempfile.TemporaryDirectory(prefix='record-check-') as tmp:
        wd = Path(tmp)
        def run(args):
            r = subprocess.run(args, cwd=wd, capture_output=True, text=True)
            commands.append({'argv': args, 'returncode': r.returncode, 'stdout': r.stdout, 'stderr': r.stderr})
            assert r.returncode == 0, r.stderr
        (wd / 'original.c').write_text(blocks[0])
        run(['cc', *flags, 'original.c', '-o', 'original'])
        run([str(wd / 'original')])
        harness = r'''
static FILE *fixture(const char *data, size_t n) {
    FILE *f = tmpfile(); assert(f);
    assert(fwrite(data, 1, n, f) == n);
    rewind(f); return f;
}
int main(void) {
    char b[5]; unsigned value = 91;
    const char data[] = "10000\n7\n12x\n1000";
    FILE *f = fixture(data, sizeof data - 1);
    assert(read_record(f,b,sizeof b) == TOO_LONG);
    assert(read_record(f,b,sizeof b) == RECORD && parse_count(b,&value) && value==7);
    assert(read_record(f,b,sizeof b) == RECORD && !parse_count(b,&value) && value==7);
    assert(read_record(f,b,sizeof b) == RECORD && parse_count(b,&value) && value==1000);
    assert(read_record(f,b,sizeof b) == END); assert(fclose(f)==0);
    const char nul[] = {'1','2',0,'x','\n','8','\n'};
    f=fixture(nul,sizeof nul);
    assert(read_record(f,b,sizeof b)==BAD_BYTE);
    assert(read_record(f,b,sizeof b)==RECORD && parse_count(b,&value) && value==8);
    assert(fclose(f)==0);
    f=fixture("\n1\n",3);
    assert(read_record(f,b,1)==RECORD && b[0]==0 && !parse_count(b,&value));
    assert(read_record(f,b,1)==TOO_LONG);
    assert(read_record(f,b,1)==END); assert(fclose(f)==0);
    f=fixture("00000",5);
    assert(read_record(f,b,sizeof b)==TOO_LONG);
    assert(read_record(f,b,sizeof b)==END); assert(fclose(f)==0);
    f=fixture("",0); assert(read_record(f,b,sizeof b)==END); assert(fclose(f)==0);
}
'''
        (wd / 'record.c').write_text(blocks[0].split('int main(void)')[0] + blocks[1] + harness)
        run(['cc', *flags, 'record.c', '-o', 'record'])
        run([str(wd / 'record')])
    report['units']['C-STREAM-PARSE'] = {'path': path, 'sha256': hashlib.sha256(note.read_bytes()).hexdigest(), 'status': 'passed', 'commands': commands, 'checks': 'Actual original parser plus actual reader; overlong recovery, exact capacity, final no newline, embedded NUL, cap1, empty EOF, syntax failure output unchanged.', 'limit': 'READ_ERROR branch inspected but real I/O failure not injected; no network timeout test.'}

expected = ['C-REPRESENTATION', 'C-STREAM-PARSE', 'ALG-BINARY', 'ALG-HASH', 'ALG-HEAP']
report['pending_units'] = [k for k in expected if report['units'].get(k, {}).get('status') != 'passed']
report['status'] = 'passed' if not report['pending_units'] else 'partial'
report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
print('Batch2 automated checks:', report['status'], '; unchanged file hashes reuse prior evidence.')
