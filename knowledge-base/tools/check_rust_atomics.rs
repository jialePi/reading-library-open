use std::sync::{Arc,Barrier,atomic::{AtomicUsize,AtomicBool,Ordering::*}};
use std::thread;
#[test]fn publication(){let data=AtomicUsize::new(0);let ready=AtomicBool::new(false);thread::scope(|s|{s.spawn(||{data.store(42,Relaxed);ready.store(true,Release);});while !ready.load(Acquire){thread::yield_now();}assert_eq!(data.load(Relaxed),42);});}
#[test]fn increment(){let n=AtomicUsize::new(0);thread::scope(|s|{for _ in 0..4{s.spawn(||{for _ in 0..1000{n.fetch_add(1,Relaxed);}});}});assert_eq!(n.load(Relaxed),4000);}
#[test]fn split_increment_loses_update(){let n=AtomicUsize::new(0);let b=Barrier::new(2);thread::scope(|s|{for _ in 0..2{s.spawn(||{let old=n.load(SeqCst);b.wait();n.store(old+1,SeqCst);});}});assert_eq!(n.load(SeqCst),1);}
#[test]fn conditional_claim(){let flag=Arc::new(AtomicBool::new(false));let wins=Arc::new(AtomicUsize::new(0));thread::scope(|s|{for _ in 0..8{let f=flag.clone();let w=wins.clone();s.spawn(move||{if f.compare_exchange(false,true,Acquire,Relaxed).is_ok(){w.fetch_add(1,Relaxed);}});}});assert_eq!(wins.load(Relaxed),1);}
