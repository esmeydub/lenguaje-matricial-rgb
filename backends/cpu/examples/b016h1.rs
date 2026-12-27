#![forbid(unsafe_code)]
mod b016h1_ir;
use b016h1_ir::{Type::*,Op::*,Node,Function,Error};
fn main(){
 let mut valid=0;let mut rejected=0;
 for k in 0..=255u32 {for op in [Add(0,2),Sub(0,2),Mul(0,2),Div(0,2)] {
 let n=[Node{ty:U24,op:Input(0)},Node{ty:U24,op:Input(1)},Node{ty:U24,op:Const(k)},Node{ty:U24,op},Node{ty:Bool,op:Lt(0,1)},Node{ty:Bool,op:Eq(0,1)},Node{ty:U24,op:Select(4,3,1)}];
 let f=Function::new(&[U24,U24],&n,6,U24).unwrap();assert_eq!(f.nodes(),&n);assert_eq!(f.params(),&[U24,U24]);assert_eq!(f.output(),6);valid+=1;
 for (i,node,e) in [(0,Node{ty:U24,op:Input(1)},Error::Signature),(2,Node{ty:U24,op:Const(0x1000000)},Error::Range),(3,Node{ty:U24,op:Add(3,0)},Error::Reference),(4,Node{ty:U24,op:Lt(0,1)},Error::Type),(6,Node{ty:U24,op:Select(0,3,1)},Error::Type),(6,Node{ty:U24,op:Select(4,5,1)},Error::Type)] {let mut q=n;q[i]=node;assert_eq!(Function::new(&[U24,U24],&q,6,U24).err(),Some(e));rejected+=1;}
 assert_eq!(Function::new(&[U24,U24],&n,7,U24).err(),Some(Error::Reference));rejected+=1;
 assert_eq!(Function::new(&[U24,U24],&n,6,Bool).err(),Some(Error::Type));rejected+=1;
 }}
 println!("B016H1_IR: PASS valid={valid} rejected={rejected}");
}
