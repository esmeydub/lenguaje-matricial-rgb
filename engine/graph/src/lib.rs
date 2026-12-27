#![forbid(unsafe_code)]
use lmrgb_types::Type;
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
pub enum Value { U24(u32), Bool(bool) }
impl Value { fn ty(self)->Type {match self {Self::U24(_)=>Type::U24,Self::Bool(_)=>Type::Bool}} }
#[derive(Clone,Copy,Debug)]
pub enum Op { Const(Value), Add(usize,usize), Sub(usize,usize), Mul(usize,usize), Div(usize,usize), Eq(usize,usize), Lt(usize,usize), Select(usize,usize,usize) }
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
pub enum Error { Budget, Reference, Type, Range, Overflow, DivisionByZero, Allocation }
const MAX:u32=0xffffff;
#[derive(Clone,Copy,Debug)]
pub struct Node {pub ty:Type,pub op:Op}
/// Immutable, validated straight-line DAG; output is an explicit node index.
pub struct Graph<'a>{nodes:&'a [Node],output:usize}
fn prior(nodes:&[Node],i:usize,j:usize)->Result<Type,Error>{if j>=i{return Err(Error::Reference)} Ok(nodes[j].ty)}
impl<'a> Graph<'a>{
 pub fn validate(nodes:&'a [Node],output:usize,limit:usize)->Result<Self,Error>{
  if nodes.len()>limit{return Err(Error::Budget)} if output>=nodes.len(){return Err(Error::Reference)}
  for (i,n) in nodes.iter().enumerate(){let t=|j|prior(nodes,i,j);let expected=match n.op{
   Op::Const(v)=>{if matches!(v,Value::U24(x) if x>MAX){return Err(Error::Range)}v.ty()},
   Op::Add(a,b)|Op::Sub(a,b)|Op::Mul(a,b)|Op::Div(a,b)|Op::Lt(a,b)=>{if t(a)?!=Type::U24||t(b)?!=Type::U24{return Err(Error::Type)}if matches!(n.op,Op::Lt(..)){Type::Bool}else{Type::U24}},
   Op::Eq(a,b)=>{if t(a)?!=t(b)?{return Err(Error::Type)}Type::Bool},
   Op::Select(c,a,b)=>{if t(c)?!=Type::Bool||t(a)?!=t(b)?{return Err(Error::Type)}t(a)?},
  };if n.ty!=expected{return Err(Error::Type)}} Ok(Self{nodes,output})
 }
 /// Reference evaluator for semantic tests only; not the target runtime.
 pub fn evaluate(&self,limit:usize)->Result<Value,Error>{
  if self.nodes.len()>limit{return Err(Error::Budget)}let mut v:Vec<Value>=Vec::new();v.try_reserve_exact(self.nodes.len()).map_err(|_|Error::Allocation)?;
  for n in self.nodes {let u=|i:usize|match v.get(i){Some(Value::U24(x))=>Ok(*x),_=>Err(Error::Type)};let x=match n.op{
   Op::Const(x)=>x,Op::Eq(a,b)=>Value::Bool(v[a]==v[b]),Op::Lt(a,b)=>Value::Bool(u(a)?<u(b)?),Op::Select(c,a,b)=>match v[c]{Value::Bool(true)=>v[a],Value::Bool(false)=>v[b],_=>return Err(Error::Type)},
   Op::Add(a,b)|Op::Sub(a,b)|Op::Mul(a,b)|Op::Div(a,b)=>{let a=u(a)?;let b=u(b)?;let r=match n.op{Op::Add(..)=>a.checked_add(b),Op::Sub(..)=>a.checked_sub(b),Op::Mul(..)=>a.checked_mul(b),Op::Div(..)=>{if b==0{return Err(Error::DivisionByZero)}Some(a/b)},_=>None}.ok_or(Error::Overflow)?;if r>MAX{return Err(Error::Overflow)}Value::U24(r)}
  };v.push(x)} Ok(v[self.output])
 }
}
#[cfg(test)]mod tests{use super::*;fn u(x:u32)->Node{Node{ty:Type::U24,op:Op::Const(Value::U24(x))}}fn n(op:Op)->Node{Node{ty:Type::U24,op}}fn b(op:Op)->Node{Node{ty:Type::Bool,op}}
#[test]fn arithmetic(){let a=[u(10),u(20),n(Op::Add(0,1)),u(3),n(Op::Mul(2,3)),n(Op::Sub(4,0)),n(Op::Div(5,1))];let g=Graph::validate(&a,4,7).unwrap();assert_eq!(g.evaluate(7),Ok(Value::U24(90)));assert_eq!(Graph::validate(&a,6,7).unwrap().evaluate(7),Ok(Value::U24(4)));}
#[test]fn selection(){let a=[u(10),u(20),b(Op::Lt(0,1)),n(Op::Select(2,0,1)),b(Op::Eq(0,3))];assert_eq!(Graph::validate(&a,4,5).unwrap().evaluate(5),Ok(Value::Bool(true)));}
#[test]fn invalid(){for a in [[u(1),n(Op::Add(1,0))],[u(1),n(Op::Add(0,2))]]{assert!(matches!(Graph::validate(&a,1,2),Err(Error::Reference)));}let a=[u(1),b(Op::Eq(0,0)),n(Op::Add(0,1))];assert!(matches!(Graph::validate(&a,2,3),Err(Error::Type)));assert!(matches!(Graph::validate(&[u(MAX+1)],0,1),Err(Error::Range)));}
#[test]fn errors(){for (a,op,e) in [(MAX,Op::Add(0,1),Error::Overflow),(0,Op::Sub(0,1),Error::Overflow),(MAX,Op::Mul(0,1),Error::Overflow),(1,Op::Div(0,2),Error::DivisionByZero)]{let nodes=[u(a),u(2),u(0),n(op)];assert_eq!(Graph::validate(&nodes,3,4).unwrap().evaluate(4),Err(e));}}
#[test]fn budgets(){let a=[u(1)];assert!(matches!(Graph::validate(&a,0,0),Err(Error::Budget)));assert!(matches!(Graph::validate(&a,1,1),Err(Error::Reference)));assert_eq!(Graph::validate(&a,0,1).unwrap().evaluate(0),Err(Error::Budget));}
}
