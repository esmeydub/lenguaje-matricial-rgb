#![forbid(unsafe_code)]
mod b016h1_ir;
use b016h1_ir::{Type,Op,Node,Function};
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
struct Key(u8,u8);
struct Call { target:Key, args:Vec<usize>, result:Type }
struct Body { key:Key, public:bool, ir:Function, calls:Vec<Call> }
// Calls consume the validated local SSA values. Their results are typed outputs
// of this composition stage, not yet SSA operands of subsequent instructions.
fn validate(b:&[Body])->Result<usize,()> {
 if b.is_empty() || b.len()>64 {return Err(())}
 let mut depth=[1usize;64];
 for (i,f) in b.iter().enumerate(){
  if b[..i].iter().any(|x|x.key==f.key)||f.calls.len()>64{return Err(())}
  for c in &f.calls {
   let j=b[..i].iter().position(|x|x.key==c.target).ok_or(())?;
   let t=&b[j];
   if t.key.0!=f.key.0 && !t.public{return Err(())}
   if c.args.len()!=t.ir.params().len() || c.result!=t.ir.nodes()[t.ir.output()].ty{return Err(())}
   for (&a,&p) in c.args.iter().zip(t.ir.params()) {if f.ir.nodes().get(a).map(|n|n.ty)!=Some(p){return Err(())}}
   depth[i]=depth[i].max(depth[j]+1);
   if depth[i]>16{return Err(())}
  }
 }
 Ok(*depth[..b.len()].iter().max().ok_or(())?)
}
fn body(key:Key,public:bool,ty:Type)->Body{
 Body{key,public,ir:Function::new(&[ty],&[Node{ty,op:Op::Input(0)}],0,ty).unwrap(),calls:vec![]}
}
fn main(){
 let mut valid=0;let mut rejected=0;
 for a in 0..32u8 {for b in 0..32u8 {
  let mut v=vec![body(Key(a,0),true,Type::U24),body(Key(b,1),true,Type::U24)];
  v[1].calls.push(Call{target:Key(a,0),args:vec![0],result:Type::U24});
  assert_eq!(validate(&v),Ok(2));valid+=1;
  v[1].calls[0].target=Key(a,2);assert!(validate(&v).is_err());rejected+=1;
  v[1].calls[0].target=Key(b,1);assert!(validate(&v).is_err());rejected+=1;
  v[1].calls[0].target=Key(a,0);
  v[1].calls[0].args[0]=1;assert!(validate(&v).is_err());rejected+=1;
  v[1].calls[0].args.clear();assert!(validate(&v).is_err());rejected+=1;
  v[1].calls[0].args.push(0);v[1].calls[0].result=Type::Bool;assert!(validate(&v).is_err());rejected+=1;
  v[1].calls[0].result=Type::U24;
  v[0]=body(Key(a,0),true,Type::Bool);assert!(validate(&v).is_err());rejected+=1;
  v[0]=body(Key(a,0),true,Type::U24);
  v[1].key=Key(a,0);assert!(validate(&v).is_err());rejected+=1;
  v[1].key=Key(a.wrapping_add(1),1);v[0].public=false;assert!(validate(&v).is_err());rejected+=1;
 }}
 let mut chain=Vec::new();for i in 0..17u8 {let mut f=body(Key(0,i),false,Type::U24);if i>0{f.calls.push(Call{target:Key(0,i-1),args:vec![0],result:Type::U24});}chain.push(f);}
 assert_eq!(validate(&chain[..16]),Ok(16));assert!(validate(&chain).is_err());
 assert_eq!((valid,rejected),(1024,8192));println!("B016H2_LINK: PASS valid={valid} rejected={rejected} depth_checks=2");
}
