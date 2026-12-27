#![forbid(unsafe_code)]
use lmrgb_grammar::Node;
use lmrgb_regions::{Region,Kind,Directory};
#[derive(Debug,PartialEq,Eq)]
pub enum Error { Invalid, Budget, Semantic }
// SysV AMD64 leaf function: no arguments, U24 result in EAX.
// Register allocation and reusable stack slots; no calls or external addresses.
pub fn compile(input:&[u8],regions:&[Region],id:u32,count:usize,output:usize,max_bytes:usize,max_code:usize)->Result<Vec<u8>,Error>{
 compile_inner::<false>(input,regions,id,count,output,max_bytes,max_code,&mut [0;4])
}
pub fn profile(input:&[u8],regions:&[Region],id:u32,count:usize,output:usize,max_bytes:usize,max_code:usize)->Result<[u128;4],Error>{let mut times=[0;4];compile_inner::<true>(input,regions,id,count,output,max_bytes,max_code,&mut times)?;Ok(times)}
fn compile_inner<const P:bool>(input:&[u8],regions:&[Region],id:u32,count:usize,output:usize,max_bytes:usize,max_code:usize,times:&mut [u128;4])->Result<Vec<u8>,Error>{
 let mut t=if P{Some(std::time::Instant::now())}else{None};
 if count==0||count>1024{return Err(Error::Budget)}

 let m=lmrgb_format::decode(input,max_bytes).map_err(|_|Error::Invalid)?;
 let (w,h)=m.dimensions();let d=Directory::new(w,h,regions,1024,max_bytes).map_err(|_|Error::Invalid)?;
 let r=d.regions().iter().find(|r|r.id==id&&r.kind==Kind::Code).ok_or(Error::Invalid)?;
 let size=r.w.checked_mul(r.h).ok_or(Error::Budget)?;
 if size>count*3{return Err(Error::Invalid)}
 let mut pixels=Vec::new();pixels.try_reserve_exact(size).map_err(|_|Error::Budget)?;
 for y in 0..r.h{for x in 0..r.w{let i=d.resolve(id,Kind::Code,x,y).map_err(|_|Error::Invalid)?;let p=m.bytes().get(i..i+3).ok_or(Error::Invalid)?;pixels.push([p[0],p[1],p[2]]);}}
 let nodes=lmrgb_regional::decode(&pixels,count,1024).map_err(|_|Error::Invalid)?;
 if let Some(start)=t {times[0]=start.elapsed().as_nanos();t=Some(std::time::Instant::now());}
 let mut typed=Vec::new();typed.try_reserve_exact(count).map_err(|_|Error::Budget)?;
 for n in &nodes {let op=match *n {Node::Const(v)=>lmrgb_graph::Op::Const(lmrgb_graph::Value::U24(v)),Node::Add(a,b)=>lmrgb_graph::Op::Add(a as usize,b as usize),Node::Mul(a,b)=>lmrgb_graph::Op::Mul(a as usize,b as usize)};typed.push(lmrgb_graph::Node{ty:lmrgb_types::Type::U24,op});}
 let value=lmrgb_graph::Graph::validate(&typed,output,1024).map_err(|_|Error::Semantic)?.evaluate(1024).map_err(|_|Error::Semantic)?;
 if let Some(start)=t {times[1]=start.elapsed().as_nanos();t=Some(std::time::Instant::now());}
 let v=match value {lmrgb_graph::Value::U24(v) if v<=0xffffff=>v,_=>return Err(Error::Semantic)};
 if let Some(start)=t {times[2]=start.elapsed().as_nanos();t=Some(std::time::Instant::now());}
 // mov eax, imm32; ret. No stack, no arithmetic, no runtime dependencies.
 if max_code<6{return Err(Error::Budget)}
 let mut result=Vec::new();result.try_reserve_exact(6).map_err(|_|Error::Budget)?;
 result.push(0xb8);result.extend(v.to_le_bytes());result.push(0xc3);
 if let Some(start)=t {times[3]=start.elapsed().as_nanos();}Ok(result)
}
