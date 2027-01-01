#[derive(Debug,PartialEq)] enum Error {Missing,Invalid,Range,Overflow}
fn quantity(s:Option<&str>)->Result<u32,Error>{
 let raw=s.ok_or(Error::Missing)?;
 let n=raw.parse::<u32>().map_err(|_|Error::Invalid)?;
 if !(1..=100).contains(&n){return Err(Error::Range)}
 Ok(n)
}
fn charge(s:Option<&str>,balance:&mut u32)->Result<(),Error>{
 let n=quantity(s)?;
 let next=balance.checked_sub(n).ok_or(Error::Overflow)?;
 *balance=next;Ok(())
}
#[test]fn partitions(){assert_eq!(quantity(None),Err(Error::Missing));for s in ["","x","-1","4294967296"]{assert_eq!(quantity(Some(s)),Err(Error::Invalid));}for s in ["0","101"]{assert_eq!(quantity(Some(s)),Err(Error::Range));}for s in ["1","100"]{assert!(quantity(Some(s)).is_ok());}}
#[test]fn transactional_update(){let mut b=50;assert_eq!(charge(Some("60"),&mut b),Err(Error::Overflow));assert_eq!(b,50);charge(Some("10"),&mut b).unwrap();assert_eq!(b,40);assert_eq!(charge(Some("x"),&mut b),Err(Error::Invalid));assert_eq!(b,40);}
#[test]fn short_circuit(){let mut visited=0;let r:Result<Vec<_>,_>=[Some("1"),Some("x"),Some("2")].into_iter().map(|s|{visited+=1;quantity(s)}).collect();assert_eq!(r,Err(Error::Invalid));assert_eq!(visited,2);}
#[test]fn transpose(){let missing:Option<Result<u32,Error>>=None;assert_eq!(missing.transpose(),Ok(None));assert_eq!(Some(Ok::<u32,Error>(3)).transpose(),Ok(Some(3)));assert_eq!(Some(Err::<u32,_>(Error::Invalid)).transpose(),Err(Error::Invalid));}
