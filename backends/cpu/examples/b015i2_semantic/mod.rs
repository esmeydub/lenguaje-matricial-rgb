#![forbid(unsafe_code)]
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
pub enum Node { Input(u8), Const(u32), Add(usize,usize), Mul(usize,usize), Sub(usize,usize), Div(usize,usize) }
#[derive(Debug,PartialEq,Eq)]
pub enum Error { Structure, Range, Overflow, DivisionByZero, Allocation }
pub struct Program { nodes:Vec<Node>, output:usize, inputs:usize }
impl Program {
 pub fn new(nodes:&[Node],output:usize,inputs:usize)->Result<Self,Error>{
  if nodes.is_empty() || nodes.len()>1024 || output>=nodes.len() || inputs>2 || nodes.len()<inputs{return Err(Error::Structure)}
  for (i,&n) in nodes.iter().enumerate(){
   if i<inputs {if n!=Node::Input(i as u8){return Err(Error::Structure)} continue}
   match n {Node::Input(_)=>return Err(Error::Structure),Node::Const(v) if v>0xffffff=>return Err(Error::Range),Node::Const(_)=>{},Node::Add(a,b)|Node::Mul(a,b)|Node::Sub(a,b)|Node::Div(a,b)=>if a>=i||b>=i{return Err(Error::Structure)}}
  }
  let mut v=Vec::new();v.try_reserve_exact(nodes.len()).map_err(|_|Error::Allocation)?;v.extend_from_slice(nodes);Ok(Self{nodes:v,output,inputs})
 }
 pub fn dynamic(p:&[[u8;3]])->Result<Self,Error>{
  if !(3..=257).contains(&p.len()) || p[0]!=[4,0,0] || p[1]!=[4,1,0]{return Err(Error::Structure)}
  let [op,out,z]=p[p.len()-1];if op!=7||z!=0{return Err(Error::Structure)}
  let mut n=Vec::new();n.try_reserve_exact(p.len()-1).map_err(|_|Error::Allocation)?;n.extend([Node::Input(0),Node::Input(1)]);
  for &[op,a,b] in &p[2..p.len()-1]{let (x,y)=(a as usize,b as usize);n.push(match op{1=>Node::Const((x*256+y) as u32),2=>Node::Add(x,y),3=>Node::Mul(x,y),5=>Node::Sub(x,y),6=>Node::Div(x,y),_=>return Err(Error::Structure)});}
  Self::new(&n,out as usize,2)
 }
 pub fn closed(p:&[lmrgb_grammar::Node],output:usize)->Result<Self,Error>{
  if p.len()>1024{return Err(Error::Structure)} let mut n=Vec::new();n.try_reserve_exact(p.len()).map_err(|_|Error::Allocation)?;
  for v in p {n.push(match *v{lmrgb_grammar::Node::Const(x)=>Node::Const(x),lmrgb_grammar::Node::Add(a,b)=>Node::Add(a as usize,b as usize),lmrgb_grammar::Node::Mul(a,b)=>Node::Mul(a as usize,b as usize)});}Self::new(&n,output,0)
 }
 pub fn evaluate(&self,args:&[u32])->Result<u32,Error>{
  if args.len()!=self.inputs{return Err(Error::Structure)} if args.iter().any(|&x|x>0xffffff){return Err(Error::Range)}
  let mut v:Vec<u32>=Vec::new();v.try_reserve_exact(self.nodes.len()).map_err(|_|Error::Allocation)?;
  for &n in &self.nodes {let z=match n{Node::Input(i)=>args[i as usize],Node::Const(x)=>x,Node::Add(a,b)=>v[a].checked_add(v[b]).ok_or(Error::Overflow)?,Node::Mul(a,b)=>v[a].checked_mul(v[b]).ok_or(Error::Overflow)?,Node::Sub(a,b)=>v[a].checked_sub(v[b]).ok_or(Error::Overflow)?,Node::Div(a,b)=>v[a].checked_div(v[b]).ok_or(Error::DivisionByZero)?};if z>0xffffff{return Err(Error::Overflow)}v.push(z);}Ok(v[self.output])
 }
}
