#![forbid(unsafe_code)]
use lmrgb_grammar::{Node,Profile,encode,decode,Error};
use std::{hint::black_box,time::Instant,mem::size_of};
fn median(mut v:Vec<u128>)->u128 {v.sort_unstable();v[v.len()/2]}
fn main(){
 println!("case,profile,nodes,pixels,bytes,capacity_bytes,decoded_capacity_bytes,encode_p50_ns,decode_p50_ns,encode_p95_ns,decode_p95_ns");
 for (name,n,wide) in [("small",128,false),("boundary",257,false),("chain",4096,false),("wide",65536,true)] {
 let nodes:Vec<Node>=(0..n).map(|i|if i==0||i%4==0 {Node::Const(if wide {0xffffff-(i as u32)} else {i as u32%256})} else {Node::Add(i as u32-1,0)}).collect();
 for p in [Profile::A,Profile::B,Profile::C] {
 let e=match encode(p,&nodes,n*3){Ok(e)=>e,Err(Error::Range) if matches!(p,Profile::A)=>{println!("{name},{p:?},{n},UNREPRESENTABLE");continue},Err(e)=>panic!("{e:?}")};
 let d=decode(p,&e,n).unwrap();assert_eq!(d,nodes);assert_eq!(encode(p,&d,n*3).unwrap(),e);
 for _ in 0..5 {black_box(encode(p,black_box(&nodes),n*3).unwrap());black_box(decode(p,black_box(&e),n).unwrap());}
 let(mut a,mut b)=(Vec::new(),Vec::new());
 for _ in 0..31 {let t=Instant::now();let x=black_box(encode(p,black_box(&nodes),n*3).unwrap());a.push(t.elapsed().as_nanos());drop(x);let t=Instant::now();let x=black_box(decode(p,black_box(&e),n).unwrap());b.push(t.elapsed().as_nanos());drop(x);}
 a.sort_unstable();b.sort_unstable();let ap=a[29];let bp=b[29];
 println!("{name},{p:?},{n},{},{},{},{},{},{},{ap},{bp}",e.len(),e.len()*3,e.capacity()*3,d.capacity()*size_of::<Node>(),median(a),median(b));
 }
 }
 println!("B006_EQUIVALENCE: PASS");
}
