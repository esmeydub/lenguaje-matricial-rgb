#![forbid(unsafe_code)]
use lmrgb_grammar::Node;
use lmrgb_regions::{Region,Kind,Directory};
#[derive(Debug,PartialEq,Eq)]
pub enum Error { Invalid, Budget, Semantic }
// SysV AMD64 leaf function: no arguments, U24 result in EAX.
// Every node owns a distinct four-byte stack slot. No calls or external addresses.
pub fn compile(input:&[u8],regions:&[Region],id:u32,count:usize,output:usize,max_bytes:usize,max_code:usize)->Result<Vec<u8>,Error>{
 if count==0||count>1024{return Err(Error::Budget)}

 let m=lmrgb_format::decode(input,max_bytes).map_err(|_|Error::Invalid)?;
 let (w,h)=m.dimensions();let d=Directory::new(w,h,regions,1024,max_bytes).map_err(|_|Error::Invalid)?;
 let r=d.regions().iter().find(|r|r.id==id&&r.kind==Kind::Code).ok_or(Error::Invalid)?;
 let size=r.w.checked_mul(r.h).ok_or(Error::Budget)?;
 if size>count*3{return Err(Error::Invalid)}
 let mut pixels=Vec::new();pixels.try_reserve_exact(size).map_err(|_|Error::Budget)?;
 for y in 0..r.h{for x in 0..r.w{let i=d.resolve(id,Kind::Code,x,y).map_err(|_|Error::Invalid)?;let p=m.bytes().get(i..i+3).ok_or(Error::Invalid)?;pixels.push([p[0],p[1],p[2]]);}}
 let nodes=lmrgb_regional::decode(&pixels,count,1024).map_err(|_|Error::Invalid)?;
 let mut typed=Vec::new();typed.try_reserve_exact(count).map_err(|_|Error::Budget)?;
 for n in &nodes {let op=match *n {Node::Const(v)=>lmrgb_graph::Op::Const(lmrgb_graph::Value::U24(v)),Node::Add(a,b)=>lmrgb_graph::Op::Add(a as usize,b as usize),Node::Mul(a,b)=>lmrgb_graph::Op::Mul(a as usize,b as usize)};typed.push(lmrgb_graph::Node{ty:lmrgb_types::Type::U24,op});}
 lmrgb_graph::Graph::validate(&typed,output,1024).map_err(|_|Error::Semantic)?.evaluate(1024).map_err(|_|Error::Semantic)?;
 emit(&nodes,output,max_code)
}
fn slot(i:usize)->[u8;4]{((i*4) as u32).to_le_bytes()}
fn emit(nodes:&[Node],output:usize,max_code:usize)->Result<Vec<u8>,Error>{
 if nodes.is_empty()||nodes.len()>1024||output>=nodes.len(){return Err(Error::Invalid)}
 let mut size=22usize;for n in nodes{size+=match n{Node::Const(_)=>12,Node::Add(..)=>21,Node::Mul(..)=>22};}
 if size>max_code{return Err(Error::Budget)}
 let mut b=Vec::new();b.try_reserve_exact(size).map_err(|_|Error::Budget)?;
 let frame=((nodes.len()*4+15)&!15) as u32;
 b.extend([0x48,0x81,0xec]);b.extend(frame.to_le_bytes());
 for (i,n) in nodes.iter().enumerate(){match *n{
 Node::Const(v)=>{b.push(0xb8);b.extend(v.to_le_bytes());},
 Node::Add(a,c)|Node::Mul(a,c)=>{if a as usize>=i||c as usize>=i{return Err(Error::Invalid)}b.extend([0x8b,0x84,0x24]);b.extend(slot(a as usize));if matches!(n,Node::Add(..)){b.extend([0x03,0x84,0x24]);}else{b.extend([0x0f,0xaf,0x84,0x24]);}b.extend(slot(c as usize));}
 }b.extend([0x89,0x84,0x24]);b.extend(slot(i));}
 b.extend([0x8b,0x84,0x24]);b.extend(slot(output));b.extend([0x48,0x81,0xc4]);b.extend(frame.to_le_bytes());b.push(0xc3);
 if b.len()!=size{return Err(Error::Invalid)}Ok(b)
}
