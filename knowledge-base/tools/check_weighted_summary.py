"""遍历独立输入目录，普通 *.score 文件各有两行 ASCII，以 LF 结尾。
分数为 0 到 100 的规范十进制数，第二行为 weight=1 或 weight=2。
至多 1000 份。假定目录稳定，单写者。本例手算 4 份，10+40+30+80=160。
python3 knowledge-base/tools/check_weighted_summary.py 运行自检。传入输入目录、目标文件两个参数时运行汇总。
"""
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def publish(root, target):
    source = Path(root).resolve()
    dest = Path(target).absolute()
    out = dest.parent.resolve()
    if not source.is_dir() or not out.is_dir():
        return 11
    if source == out or source in out.parents:
        return 12
    try:
        result = subprocess.run(
            ['find', str(source), '-type', 'f', '-name', '*.score', '-print0'],
            stdout=subprocess.PIPE, check=True)
    except (OSError, subprocess.CalledProcessError):
        return 20
    if not result.stdout:
        return 32
    paths = result.stdout.split(b'\0')
    if paths.pop():
        return 20
    if len(paths) > 1000:
        return 30
    total = 0
    for raw in sorted(paths):
        try:
            with open(raw, 'rb') as stream:
                record = stream.read(15)
        except OSError:
            return 31
        match = re.fullmatch(rb'(0|[1-9][0-9]?|100)\nweight=([12])\n', record)
        if not match:
            return 30
        total += int(match[1]) * int(match[2])
    try:
        with tempfile.TemporaryDirectory(dir=out) as folder:
            stage = Path(folder) / 'summary'
            stage.write_bytes(f'count={len(paths)}\ntotal={total}\n'.encode('ascii'))
            os.replace(stage, dest)
    except OSError:
        return 40
    return 0


def check():
    with tempfile.TemporaryDirectory() as folder:
        base = Path(folder)
        source = base / 'in'
        source.mkdir()
        dest = base / 'summary'
        dest.write_bytes(b'previous-result\n')
        for name, value, weight in [('plain',10,1), ('two words',20,2),
                                    ('line\nbreak',30,1), ('-dash',40,2)]:
            path = source / (name + '.score')
            path.write_bytes(f'{value}\nweight={weight}\n'.encode('ascii'))

        def test(label, expected_code, count=None):
            before = dest.read_bytes()
            run = subprocess.run([sys.executable, __file__, str(source), str(dest)],
                                 capture_output=True, text=True)
            after = dest.read_bytes()
            print(label, run.returncode, before, after)
            assert run.returncode == expected_code, run.stderr
            expected = f'count={count}\ntotal=160\n'.encode('ascii') if count else before
            assert after == expected

        test('四份', 0, 4)
        last = source / 'two words.score'
        for label, line in [('多余', b'weight=2x\n'), ('缺行',b''), ('越界', b'weight=3\n')]:
            last.write_bytes(b'20\n' + line)
            test(label, 30)
        last.write_bytes(b'20\nweight=2\n')
        (source / 'with\ttab.score').write_bytes(b'0\nweight=2\n')
        test('补录', 0, 5)
        test('重复', 0, 5)


if __name__ == '__main__':
    if len(sys.argv) == 1:
        check()
    elif len(sys.argv) == 3:
        code = publish(*sys.argv[1:])
        if code:
            print('汇总失败，状态码', code, file=sys.stderr)
        sys.exit(code)
    else:
        sys.exit(10)
