"""Execute only safe fenced examples from fixed pilot units 6–10."""
from pathlib import Path
import hashlib,json,re,subprocess,tempfile
from urllib.parse import unquote
b=Path(__file__).resolve().parents[1]
d=json.loads((b/'index/pilot-run20.json').read_text())
results=[]
with tempfile.TemporaryDirectory() as td:
 w=Path(td)
 for item in d['items'][5:10]:
  p=b/item['path']; text=p.read_text(); blocks=re.findall(r'```c\n(.*?)```',text,re.S)
  files=[]
  for j,code in enumerate(blocks):
   name=['bounded.h','bounded.c','main.c'][j] if item['order']==10 else f'u{item["order"]}_{j}.c'
   f=w/name; f.write_text(code)
   if f.suffix=='.c': files.append(str(f))
  exe=w/f'u{item["order"]}'
  cmd=['cc','-std=c11','-Wall','-Wextra','-Werror','-pedantic','-fsanitize=address,undefined',*files,'-o',str(exe)]
  subprocess.run(cmd,check=True,capture_output=True)
  cases=[]
  if item['order']==8:
   for name,payload,expected in [('empty',b'',b'0 0\n'),('text',b'A\nB',b'3 1\n'),('binary',bytes([0,255,10]),b'3 1\n')]:
    f=w/name; f.write_bytes(payload); r=subprocess.run([str(exe),str(f)],capture_output=True); assert (r.returncode,r.stdout,r.stderr)==(0,expected,b''); cases.append(name)
   for args,status in [([],2),([str(w/'missing')],1)]:
    r=subprocess.run([str(exe),*args],capture_output=True); assert (r.returncode,r.stdout,r.stderr)==(status,b'',b'')
   cases+=['missing path','missing argument']
  else:
   r=subprocess.run([str(exe)],capture_output=True); assert (r.returncode,r.stdout,r.stderr)==(0,b'',b''); cases=['embedded assertions']
  for code in re.findall(r'```python\n(.*?)```',text,re.S): exec(compile(code,str(p),'exec'),{}); cases.append('ownership failure injection: 0,1,2')
  for target in re.findall(r'\]\(([^)]+)\)',text):
   if '://' not in target: assert (p.parent/unquote(target.split('#')[0])).exists(),target
  results.append({'order':item['order'],'path':item['path'],'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'compiler_command':cmd,'cases':cases,'result':'passed'})
report={'scope':[6,7,8,9,10],'results':results,'limitations':['No undefined examples executed.','Real malloc failure, read/close errors and UINTMAX_MAX-sized files were not forced; ownership failure model is not a real allocator test.','Compilation and assertions do not establish all semantic contracts.']}
(b/'index/pilot-run20-batch2-checks.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print('Safe code checks passed for units 6–10.')
