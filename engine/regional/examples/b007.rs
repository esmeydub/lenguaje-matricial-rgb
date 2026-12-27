#![forbid(unsafe_code)]
use lmrgb_grammar::{Node,Profile,encode,decode};
use lmrgb_regional as c2;
use std::{hint::black_box,time::Instant,mem::size_of};
fn main(){println!("case,profile,nodes,pixels,bytes,capacity_bytes,decoded_capacity_bytes,encode_p50_ns,decode_p50_ns,encode_p95_ns,decode_p95_ns");
for (name,n,wide) in [("small",128,false),("boundary",257,false),("chain",4096,false),("wide",65536,true)]{
let nodes:Vec<_>=(0..n).map(|i|if i==0||i%4==0{Node::Const(if wide{0xffffff-i as u32}else{i as u32%256})}else{Node::Add(i as u32-1,0)}).collect();
for p in ["B","C","C2"]{let enc=|x:&[Node]|match p{"B"=>encode(Profile::B,x,n*3).unwrap(),"C"=>encode(Profile::C,x,n*3).unwrap(),_=>c2::encode(x,n*3).unwrap()};let dec=|x:&[[u8;3]]|match p{"B"=>decode(Profile::B,x,n).unwrap(),"C"=>decode(Profile::C,x,n).unwrap(),_=>c2::decode(x,n,n).unwrap()};let e=enc(&nodes);let d=dec(&e);assert_eq!(d,nodes);assert_eq!(enc(&d),e);if p=="C2"{assert!(e.len()<=encode(Profile::C,&nodes,n*3).unwrap().len());}
for _ in 0..5{black_box(enc(&nodes));black_box(dec(&e));}let(mut a,mut b)=(Vec::new(),Vec::new());for _ in 0..31{let t=Instant::now();let x=black_box(enc(black_box(&nodes)));a.push(t.elapsed().as_nanos());drop(x);let t=Instant::now();let x=black_box(dec(black_box(&e)));b.push(t.elapsed().as_nanos());drop(x);}a.sort_unstable();b.sort_unstable();println!("{name},{p},{n},{},{},{},{},{},{},{},{}",e.len(),e.len()*3,e.capacity()*3,d.capacity()*size_of::<Node>(),a[15],b[15],a[29],b[29]);}}
println!("B007_EQUIVALENCE: PASS");}
