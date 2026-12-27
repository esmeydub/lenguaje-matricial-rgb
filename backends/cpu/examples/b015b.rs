#![forbid(unsafe_code)]
use lmrgb_grammar::Node;
#[derive(Debug,PartialEq,Eq)]
enum Error { Bounds, Reference, Allocation }
// Closed intervals: inputs and result coexist at the instruction boundary.
fn analyze(nodes:&[Node],output:usize)->Result<(Vec<usize>,usize),Error>{
 let n=nodes.len(); if n==0||n>1024||output>=n{return Err(Error::Bounds)}
 let mut last=Vec::new();last.try_reserve_exact(n).map_err(|_|Error::Allocation)?;last.extend(0..n);
 for (i,node) in nodes.iter().enumerate(){if let Node::Add(a,b)|Node::Mul(a,b)=*node{for r in [a as usize,b as usize]{if r>=i{return Err(Error::Reference)}last[r]=i;}}}
 last[output]=n;
 let mut ends=Vec::new();ends.try_reserve_exact(n+1).map_err(|_|Error::Allocation)?;ends.resize(n+1,0usize);
 for &e in &last{ends[e]+=1;}
 let(mut live,mut peak)=(0usize,0usize);for &end in &ends[..n]{live+=1;peak=peak.max(live);live-=end;}assert_eq!(live,ends[n]);Ok((last,peak))
}
fn oracle(nodes:&[Node],out:usize)->(Vec<usize>,usize){let n=nodes.len();let mut last=Vec::new();for r in 0..n{let mut e=r;for (i,node) in nodes.iter().enumerate().skip(r+1){match *node{Node::Add(a,b)|Node::Mul(a,b) if a as usize==r||b as usize==r=>e=i,_=>{}}}last.push(if r==out{n}else{e});}let peak=(0..n).map(|i|(0..=i).filter(|&r|last[r]>=i).count()).max().unwrap();(last,peak)}
fn next(s:&mut u64)->u32{*s=s.wrapping_mul(6364136223846793005).wrapping_add(1);(*s>>32) as u32}
fn main(){use Node::*;let a=[Const(10),Const(20),Add(0,1),Const(3),Mul(2,3)];assert_eq!(analyze(&a,4),Ok((vec![2,2,4,4,5],3)));assert_eq!(analyze(&[Const(1),Add(0,0),Const(2)],0),Ok((vec![3,1,2],2)));assert_eq!(analyze(&[],0),Err(Error::Bounds));assert_eq!(analyze(&[Const(1)],1),Err(Error::Bounds));assert_eq!(analyze(&[Add(0,0)],0),Err(Error::Reference));assert_eq!(analyze(&[Const(1),Mul(0,2)],0),Err(Error::Reference));assert_eq!(analyze(&vec![Const(0);1025],0),Err(Error::Bounds));let mut seed=0x524742u64;let(mut total,mut peaks,mut digest)=(0usize,0usize,0xcbf29ce484222325u64);for i in 0..10000{let n=if i%100==0{1024}else{1+(next(&mut seed)%64) as usize};let mut nodes=Vec::new();for j in 0..n{nodes.push(if j==0||next(&mut seed)%4==0{Const(0)}else{let a=next(&mut seed)%j as u32;let b=next(&mut seed)%j as u32;if j%2==0{Add(a,b)}else{Mul(a,b)}});}let out=next(&mut seed) as usize%n;let (last,peak)=analyze(&nodes,out).unwrap();assert_eq!((last.clone(),peak),oracle(&nodes,out));total+=n;peaks+=peak;for x in last.into_iter().chain([peak]){digest=(digest^x as u64).wrapping_mul(1099511628211);}}println!("B015B_CASES: 10000 PASS\nB015B_NODES: {total}\nB015B_SUM_PEAK: {peaks}\nB015B_DIGEST: {digest:016x}");}
