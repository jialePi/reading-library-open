import os
import subprocess
import tempfile

def run(src, cwd):
    env = {'PATH': os.environ.get('PATH', '/usr/bin:/bin'), 'LC_ALL': 'C'}
    r = subprocess.run(['/bin/bash', '--noprofile', '--norc', '-c', src],
                       cwd=cwd, env=env, text=True, capture_output=True, timeout=10)
    assert r.returncode == 0, (r.returncode, r.stderr)
    return r.stdout, r.stderr

with tempfile.TemporaryDirectory() as d:
    from pathlib import Path
    p = Path(d)
    definition = "emit() { printf 'out\\n'; printf 'err\\n' >&2; }; "
    assert run(definition + 'emit >both.txt 2>&1', d) == ('', '')
    assert (p/'both.txt').read_text() == 'out\nerr\n'
    assert run(definition + 'emit 2>&1 >only-out.txt', d) == ('err\n', '')
    assert (p/'only-out.txt').read_text() == 'out\n'
    assert run(definition + 'emit 2>&1 | cat', d) == ('out\nerr\n', '')
    assert run(definition + 'emit >routed.txt | cat', d) == ('', 'err\n')
    base = "producer() { printf 'usable\\n'; return 7; }; "
    assert run(base + "set +o pipefail; producer | cat; printf '%s\\n' \"$?\"",d)[0] == 'usable\n0\n'
    assert run(base + '''set -o pipefail
producer | cat
snapshot=("$?" "${PIPESTATUS[@]}")
printf '%s ' "${snapshot[@]}"
''',d)[0] == 'usable\n7 7 0 '
    assert run('''set -o pipefail
(exit 7) | (exit 3) | cat
snapshot=("$?" "${PIPESTATUS[@]}")
printf '%s ' "${snapshot[@]}"
''',d)[0] == '3 7 3 0 '
    assert run("n=0; printf 'a\\nb\\n' | while IFS= read -r line; do n=$((n+1)); done; printf '%s' \"$n\"",d)[0] == '0'
    (p/'input.txt').write_text('a\nb\n')
    assert run('n=0; while IFS= read -r line; do n=$((n+1)); done <input.txt; printf "%s" "$n"',d)[0] == '2'
    assert run('n=0; ( n=9 ); printf "%s " "$n"; { n=9; }; printf "%s" "$n"',d)[0] == '0 9'
print('Bash pipeline redirection, status snapshots and subshell checks passed')
