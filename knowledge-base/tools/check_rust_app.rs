#[derive(Debug,PartialEq)]enum Error{Config,Invalid,Missing,Conflict,Unavailable}
fn limit(cli:Option<&str>,env:Option<&str>)->Result<u32,Error>{let n=cli.or(env).unwrap_or("10").parse::<u32>().map_err(|_|Error::Config)?;if n==0||n>100{return Err(Error::Config)}Ok(n)}
trait Store{fn reserve(&mut self,id:u32,n:u32)->Result<(),Error>;}
fn order(s:&mut impl Store,id:u32,n:u32)->Result<(),Error>{if id==0||n==0{return Err(Error::Invalid)}s.reserve(id,n)}
fn status(r:Result<(),Error>)->u16{match r{Ok(())=>201,Err(Error::Config)=>500,Err(Error::Invalid)=>400,Err(Error::Missing)=>404,Err(Error::Conflict)=>409,Err(Error::Unavailable)=>503}}
struct Fake{calls:usize,result:Result<(),Error>}
impl Store for Fake{fn reserve(&mut self,_:u32,_:u32)->Result<(),Error>{self.calls+=1;std::mem::replace(&mut self.result,Ok(()))}}
#[test]fn configuration(){assert_eq!(limit(None,None),Ok(10));assert_eq!(limit(None,Some("20")),Ok(20));assert_eq!(limit(Some("3"),Some("bad")),Ok(3));assert_eq!(limit(Some("bad"),Some("20")),Err(Error::Config));for s in ["0","101"]{assert_eq!(limit(Some(s),None),Err(Error::Config));}}
#[test]fn validation_before_io(){let mut f=Fake{calls:0,result:Ok(())};assert_eq!(order(&mut f,0,1),Err(Error::Invalid));assert_eq!(f.calls,0);assert_eq!(order(&mut f,1,2),Ok(()));assert_eq!(f.calls,1);}
#[test]fn errors(){for (e,code) in [(Error::Missing,404),(Error::Conflict,409),(Error::Unavailable,503)]{let mut f=Fake{calls:0,result:Err(e)};assert_eq!(status(order(&mut f,1,1)),code);assert_eq!(f.calls,1);}assert_eq!(status(Err(Error::Invalid)),400);assert_eq!(status(Ok(())),201);}
