"""Compile positive and negative examples; assert structured diagnostic codes."""
import subprocess,tempfile,pathlib,json
ok=r'''fn pick<'a>(x:&'a str,y:&'a str)->&'a str { if x.len()>=y.len(){x}else{y} }
fn first<'a>(x:&'a str,_y:&str)->&'a str{x}
fn main(){
 let s=String::from("abc"); let t=s; assert_eq!(t,"abc");
 let x=7; let y=x; assert_eq!(x+y,14);
 let mut s=String::from("hi"); let r=&s; assert_eq!(r.len(),2); s.push('!'); assert_eq!(s,"hi!");
 let a=String::from("long"); {let b=String::from("x");assert_eq!(pick(&a,&b),"long");}
 let r; {let b=String::from("x");r=first(&a,&b);}assert_eq!(r,"long");
 let mut pair=(1,2); let p=&mut pair.0;let q=&mut pair.1;*p+=3;*q+=4;assert_eq!(pair,(4,6));
 let own={let local=String::from("saved");local};assert_eq!(own,"saved");
}'''
cases={
'move':('E0382','fn main(){let s=String::from("abc");let _t=s;println!("{}",s);}'),
'overlap':('E0502','fn main(){let mut s=String::from("hi");let r=&s;s.push(\'!\');println!("{}",r);}'),
'double_mut':('E0499','fn main(){let mut n=0;let a=&mut n;let b=&mut n;*a+=1;*b+=1;}'),
'local':('E0515',"fn bad<'a>()->&'a str{let s=String::from(\"x\");&s} fn main(){}"),
'ambiguous':('E0106','fn pick(x:&str,y:&str)->&str{if x.len()>y.len(){x}else{y}}fn main(){}'),
'short':('E0597',"fn pick<'a>(x:&'a str,y:&'a str)->&'a str{if x.len()>y.len(){x}else{y}} fn main(){let a=String::from(\"long\");let r;{let b=String::from(\"x\");r=pick(&a,&b);}println!(\"{}\",r);}")}
with tempfile.TemporaryDirectory() as td:
 p=pathlib.Path(td)
 for name,src,code in [('ok',ok,None)]+[(n,s,c) for n,(c,s) in cases.items()]:
  f=p/(name+'.rs');f.write_text(src)
  r=subprocess.run(['rustc','--edition=2024','--error-format=json',str(f),'-o',str(p/name)],capture_output=True,text=True)
  if code:
   diagnostics=[json.loads(l) for l in r.stderr.splitlines() if l.startswith('{')]
   codes={x['code']['code'] for x in diagnostics if x.get('code')}
   assert r.returncode!=0 and code in codes,(name,r.stderr)
  else:
   assert r.returncode==0,r.stderr
   subprocess.run([str(p/name)],check=True)
print(subprocess.check_output(['rustc','--version'],text=True).strip())
print('PASS: edition2024 runtime assertions and six expected diagnostic codes')
