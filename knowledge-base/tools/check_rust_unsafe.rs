#![deny(unsafe_op_in_unsafe_fn)]
fn split(bytes:&mut [u8],mid:usize)->Option<(&mut [u8],&mut [u8])>{
 if mid>bytes.len(){return None;}
 let len=bytes.len();let ptr=bytes.as_mut_ptr();
 // SAFETY: input owns an exclusive valid slice; checked mid; both ranges
 // are in the same allocation, disjoint, and borrow no longer than input.
 unsafe{Some((std::slice::from_raw_parts_mut(ptr,mid),std::slice::from_raw_parts_mut(ptr.add(mid),len-mid)))}
}
#[test]fn exhaustive_boundaries(){for n in 0..20{for mid in 0..=n{let mut a=vec![0;n];let (l,r)=split(&mut a,mid).unwrap();assert_eq!((l.len(),r.len()),(mid,n-mid));l.fill(1);r.fill(2);assert_eq!(a,[vec![1;mid],vec![2;n-mid]].concat());}let mut a=vec![3;n];assert!(split(&mut a,n+1).is_none());assert_eq!(a,vec![3;n]);}}
unsafe extern "C" {fn strlen(s:*const std::ffi::c_char)->usize;}
#[test]fn ffi_cstring(){let s=std::ffi::CString::new("abc").unwrap();let n=unsafe{strlen(s.as_ptr())};assert_eq!(n,3);assert!(std::ffi::CString::new(b"a\0b".to_vec()).is_err());}
#[test]fn auto_traits(){fn both<T:Send+Sync>(){}both::<std::sync::Arc<std::sync::Mutex<Vec<u8>>>>();}
