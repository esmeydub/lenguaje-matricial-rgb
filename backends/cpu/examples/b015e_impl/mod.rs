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
fn analyze(nodes:&[Node],output:usize)->Result<(Vec<usize>,usize),Error>{
 let n=nodes.len(); if n==0||n>1024||output>=n{return Err(Error::Invalid)}
 let mut last=Vec::new();last.try_reserve_exact(n).map_err(|_|Error::Budget)?;last.extend(0..n);
 for (i,node) in nodes.iter().enumerate(){if let Node::Add(a,b)|Node::Mul(a,b)=*node{for r in [a as usize,b as usize]{if r>=i{return Err(Error::Invalid)}last[r]=i;}}}
 last[output]=n;
 let mut ends=Vec::new();ends.try_reserve_exact(n+1).map_err(|_|Error::Budget)?;ends.resize(n+1,0usize);
 for &e in &last{ends[e]+=1;}
 let(mut live,mut peak)=(0usize,0usize);for &end in &ends[..n]{live+=1;peak=peak.max(live);live-=end;}assert_eq!(live,ends[n]);Ok((last,peak))
}
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
enum Location { Reg(usize), Stack(usize) }
fn allocate(nodes:&[Node],out:usize)->Result<Vec<Location>,Error>{
 let (last,_)=analyze(nodes,out)?;
 let mut owners=[None::<usize>;8]; let mut slots:Vec<usize>=Vec::new();slots.try_reserve_exact(nodes.len()).map_err(|_|Error::Budget)?;
 let mut plan=Vec::new();plan.try_reserve_exact(nodes.len()).map_err(|_|Error::Budget)?;
 for i in 0..nodes.len(){
  for owner in &mut owners {if owner.is_some_and(|r|last[r]<i){*owner=None;}}
  if let Some(r)=owners.iter().position(Option::is_none){owners[r]=Some(i);plan.push(Location::Reg(r));}
  else {let r=if let Some(r)=slots.iter().position(|&owner|last[owner]<i){slots[r]=i;r}else{slots.push(i);slots.len()-1};plan.push(Location::Stack(r));}
 }
 Ok(plan)
}

// EAX is scratch; register numbers are architectural encodings.
const REGS:[u8;8]=[1,2,6,7,8,9,10,11];
fn operand(b:&mut Vec<u8>,op:&[u8],loc:Location){
 match loc {Location::Reg(r)=>{let r=REGS[r];if r>=8{b.push(0x41);}b.extend(op);b.push(0xc0|(r&7));},Location::Stack(s)=>{b.extend(op);b.extend([0x84,0x24]);b.extend(((s*4) as u32).to_le_bytes());}}
}
fn store(b:&mut Vec<u8>,loc:Location){operand(b,&[0x89],loc)}
fn emit(nodes:&[Node],output:usize,max_code:usize)->Result<Vec<u8>,Error>{
 let plan=allocate(nodes,output)?;
 let slots=plan.iter().filter_map(|l|match l{Location::Stack(s)=>Some(s+1),_=>None}).max().unwrap_or(0);
 let frame=((slots*4+15)&!15) as u32;
 let mut b=Vec::new();b.try_reserve_exact(nodes.len()*24+32).map_err(|_|Error::Budget)?;
 if frame!=0{b.extend([0x48,0x81,0xec]);b.extend(frame.to_le_bytes());}
 for (i,n) in nodes.iter().enumerate(){match *n{
 Node::Const(v)=>{if let Location::Reg(r)=plan[i]{let r=REGS[r];if r>=8{b.push(0x41);}b.push(0xb8+(r&7));b.extend(v.to_le_bytes());continue;}b.push(0xb8);b.extend(v.to_le_bytes());},
 Node::Add(a,c)|Node::Mul(a,c)=>{operand(&mut b,&[0x8b],plan[a as usize]);operand(&mut b,if matches!(n,Node::Add(..)){&[0x03][..]}else{&[0x0f,0xaf][..]},plan[c as usize]);}
 }store(&mut b,plan[i]);}
 operand(&mut b,&[0x8b],plan[output]);if frame!=0{b.extend([0x48,0x81,0xc4]);b.extend(frame.to_le_bytes());}b.push(0xc3);
 if b.len()>max_code{return Err(Error::Budget)}Ok(b)
}
