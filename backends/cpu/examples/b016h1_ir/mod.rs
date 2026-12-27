#![forbid(unsafe_code)]
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
pub enum Type { U24, Bool }
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
pub enum Op { Input(u8), Const(u32), Add(usize,usize), Sub(usize,usize), Mul(usize,usize), Div(usize,usize), Lt(usize,usize), Eq(usize,usize), Select(usize,usize,usize) }
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
pub enum Error { Budget, Reference, Type, Range, Signature, Allocation }
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
pub struct Node { pub ty:Type, pub op:Op }
pub struct Function { params:Vec<Type>, nodes:Vec<Node>, output:usize }
impl Function {
 pub fn new(params:&[Type],nodes:&[Node],output:usize,ret:Type)->Result<Self,Error>{
  if params.len()>16 || nodes.len()>1024 {return Err(Error::Budget)}
  if nodes.len()<params.len() {return Err(Error::Signature)}
  for (i,n) in nodes.iter().enumerate(){
   let ty=|j:usize| if j<i {Ok(nodes[j].ty)} else {Err(Error::Reference)};
   let pair=|a,b| -> Result<(),Error> {if ty(a)?!=Type::U24 || ty(b)?!=Type::U24 {Err(Error::Type)} else {Ok(())}};
   if i<params.len() && n.op!=Op::Input(i as u8){return Err(Error::Signature)}
   let expected=match n.op {
    Op::Input(k)=>{if k as usize!=i || i>=params.len(){return Err(Error::Signature)} params[i]},
    Op::Const(v)=>{if v>0xffffff{return Err(Error::Range)} Type::U24},
    Op::Add(a,b)|Op::Sub(a,b)|Op::Mul(a,b)|Op::Div(a,b)=>{pair(a,b)?;Type::U24},
    Op::Lt(a,b)|Op::Eq(a,b)=>{pair(a,b)?;Type::Bool},
    Op::Select(c,a,b)=>{if ty(c)?!=Type::Bool || ty(a)?!=ty(b)?{return Err(Error::Type)} ty(a)?}
   }; if n.ty!=expected{return Err(Error::Type)}
  }
  if nodes.get(output).ok_or(Error::Reference)?.ty!=ret{return Err(Error::Type)}
  let mut p=Vec::new();p.try_reserve_exact(params.len()).map_err(|_|Error::Allocation)?;p.extend_from_slice(params);
  let mut v=Vec::new();v.try_reserve_exact(nodes.len()).map_err(|_|Error::Allocation)?;v.extend_from_slice(nodes);
  Ok(Self{params:p,nodes:v,output})
 }
 pub fn params(&self)->&[Type]{&self.params}
 pub fn nodes(&self)->&[Node]{&self.nodes}
 pub fn output(&self)->usize{self.output}
}
