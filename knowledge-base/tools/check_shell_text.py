import os, subprocess, tempfile
from pathlib import Path
ENV={'PATH':'/usr/bin:/bin','LC_ALL':'C'}
def run(args,data=None,cwd=None):
    r=subprocess.run(args,input=data,cwd=cwd,env=ENV,capture_output=True,timeout=10)
    assert r.returncode==0,(args,r.returncode,r.stderr)
    return r.stdout
records=b'alice:10:ok\nbob:2:\nalice:10:ok\ncarol::hold\n'
accepted=run(['grep','-E','^[a-z]+:[0-9]+:[^:]*$'],records)
assert accepted==b'alice:10:ok\nbob:2:\nalice:10:ok\n'
names=run(['cut','-d',':','-f','1'],accepted)
assert run(['uniq'],names)==names
counts=run(['uniq','-c'],run(['sort'],names))
assert [line.split() for line in counts.splitlines()]==[[b'2',b'alice'],[b'1',b'bob']]
assert run(['grep','-F','a.b'],b'a.b\naxb\n')==b'a.b\n'
assert run(['grep','-E','^a.b$'],b'a.b\naxb\naxxb\n')==b'a.b\naxb\n'
with tempfile.TemporaryDirectory() as d:
    entries=['plain.txt','two words.txt','line\nbreak.txt']
    for name in entries:(Path(d)/name).touch()
    plain=run(['find','.','-type','f','-print'],cwd=d)
    assert int(run(['wc','-l'],plain))==4
    expected={('./'+name).encode() for name in entries}
    nul=run(['find','.','-type','f','-print0'],cwd=d)
    assert nul.endswith(b'\0') and set(nul[:-1].split(b'\0'))==expected
    forwarded=run(['xargs','-0','printf',r'%s\0'],nul,cwd=d)
    assert set(forwarded[:-1].split(b'\0'))==expected
    direct=run(['find','.','-type','f','-exec','printf',r'%s\0','{}','+'],cwd=d)
    assert set(direct[:-1].split(b'\0'))==expected
print('text filters and 3 filenames/4 newline records: NUL and exec checks passed')
