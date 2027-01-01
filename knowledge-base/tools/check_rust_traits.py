import subprocess,tempfile,pathlib,json
ok='''trait Source { type Item; fn next(&mut self)->Option<Self::Item>; }
struct Once(Option<i32>); impl Source for Once {type Item=i32;fn next(&mut self)->Option<i32>{self.0.take()}}
struct Pair(std::vec::IntoIter<i32>);impl Source for Pair {type Item=i32;fn next(&mut self)->Option<i32>{self.0.next()}}
fn sum<S:Source<Item=i32>+?Sized>(s:&mut S)->i32{let mut n=0;while let Some(x)=s.next(){n+=x;}n}
trait Label {fn value(&self)->i32;fn make()->Self where Self:Sized;fn echo<T>(&self,x:T)->T where Self:Sized{x}}
struct A;impl Label for A {fn value(&self)->i32{7}fn make()->Self{A}}
trait Convert<T>{fn cv(&self)->T;}struct Number;
impl Convert<i32> for Number{fn cv(&self)->i32{3}}impl Convert<String> for Number{fn cv(&self)->String{"3".into()}}
fn main(){assert_eq!(sum(&mut Once(Some(4))),4);let mut xs:Vec<Box<dyn Source<Item=i32>>>=vec![Box::new(Once(Some(4))),Box::new(Pair(vec![2,3].into_iter()))];assert_eq!(xs.iter_mut().map(|x|sum(x.as_mut())).sum::<i32>(),9);let a=A::make();let d:&dyn Label=&a;assert_eq!(d.value(),7);assert_eq!(a.echo(8),8);assert_eq!(<Number as Convert<i32>>::cv(&Number),3);assert_eq!(<Number as Convert<String>>::cv(&Number),"3");}'''
cases={
'missing':('E0191','trait S{type Item;fn get(&self)->Self::Item;}fn f(_: &dyn S){}fn main(){}'),
'generic':('E0038','trait G{fn go<T>(&self,x:T);}fn f(_: &dyn G){}fn main(){}'),
'self':('E0038','trait G{fn copy(&self)->Self;}fn f(_: &dyn G){}fn main(){}'),
'constant':('E0038','trait G{const N:i32;}fn f(_: &dyn G){}fn main(){}'),
'conflict':('E0119','trait S{type Item;}struct A;impl S for A{type Item=i32;}impl S for A{type Item=String;}fn main(){}'),
'opaque':('E0308','fn f(b:bool)->impl Iterator<Item=i32>{if b{vec![1].into_iter()}else{0..3}}fn main(){}')}
with tempfile.TemporaryDirectory() as td:
 p=pathlib.Path(td)
 for name,src,code in [('ok',ok,None)]+[(n,s,c) for n,(c,s) in cases.items()]:
  f=p/(name+'.rs');f.write_text(src);r=subprocess.run(['rustc','--edition=2024','--error-format=json',str(f),'-o',str(p/name)],capture_output=True,text=True)
  if code:
   ds=[json.loads(l) for l in r.stderr.splitlines() if l.startswith('{')];assert r.returncode and code in {v['code']['code'] for v in ds if v.get('code')},r.stderr
  else:
   assert r.returncode==0,r.stderr;subprocess.run([str(p/name)],check=True)
print(subprocess.check_output(['rustc','--version'],text=True).strip());print('PASS: static/dyn associated-type sums, Sized-gated methods, generic trait implementations; six negative diagnostics')
