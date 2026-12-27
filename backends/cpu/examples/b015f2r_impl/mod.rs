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
 lmrgb_graph::Graph::validate(&typed,output,1024).map_err(|_|Error::Semantic)?.evaluate(1024).map_err(|_|Error::Semantic)?;
 if let Some(start)=t {times[1]=start.elapsed().as_nanos();t=Some(std::time::Instant::now());}
 let (nodes,output)=prune(&nodes,output)?;
 let (nodes,output)=cse(&nodes,output)?;
 let (plan,slots)=allocate(&nodes,output)?;
 if let Some(start)=t {times[2]=start.elapsed().as_nanos();t=Some(std::time::Instant::now());}
 let result=emit(&nodes,output,max_code,plan,slots);
 if let Some(start)=t {times[3]=start.elapsed().as_nanos();}result
}
fn analyze(nodes:&[Node],output:usize)->Result<Vec<usize>,Error>{
 let n=nodes.len(); if n==0||n>1024||output>=n{return Err(Error::Invalid)}
 let mut last=Vec::new();last.try_reserve_exact(n).map_err(|_|Error::Budget)?;last.extend(0..n);
 for (i,node) in nodes.iter().enumerate(){if let Node::Add(a,b)|Node::Mul(a,b)=*node{for r in [a as usize,b as usize]{if r>=i{return Err(Error::Invalid)}last[r]=i;}}}
 last[output]=n;
 Ok(last)
}
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
enum Location { Reg(usize), Stack(usize) }
fn allocate(nodes:&[Node],out:usize)->Result<(Vec<Location>,usize),Error>{
 let last=analyze(nodes,out)?;
 let mut owners=[0usize;8]; let mut slots:Vec<usize>=Vec::new();slots.try_reserve_exact(nodes.len()).map_err(|_|Error::Budget)?;
 let mut plan=Vec::new();plan.try_reserve_exact(nodes.len()).map_err(|_|Error::Budget)?;
 for i in 0..nodes.len(){
  if let Some(r)=owners.iter().position(|owner|*owner<=i){owners[r]=last[i]+1;plan.push(Location::Reg(r));}
  else {let r=if let Some(r)=slots.iter().position(|&owner|owner<=i){slots[r]=last[i]+1;r}else{slots.push(last[i]+1);slots.len()-1};plan.push(Location::Stack(r));}
 }
 Ok((plan,slots.len()))
}

// EAX is scratch; register numbers are architectural encodings.
const REGS:[u8;8]=[1,2,6,7,8,9,10,11];
fn operand(b:&mut Vec<u8>,op:&[u8],loc:Location){
 match loc {Location::Reg(r)=>{let r=REGS[r];if r>=8{b.push(0x41);}b.extend(op);b.push(0xc0|(r&7));},Location::Stack(s)=>{b.extend(op);b.extend([0x84,0x24]);b.extend(((s*4) as u32).to_le_bytes());}}
}
fn store(b:&mut Vec<u8>,loc:Location){operand(b,&[0x89],loc)}
fn emit(nodes:&[Node],output:usize,max_code:usize,plan:Vec<Location>,slots:usize)->Result<Vec<u8>,Error>{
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

// Called only after complete semantic validation. Backward edges form a DAG.
fn prune(nodes:&[Node],out:usize)->Result<(Vec<Node>,usize),Error>{
 let n=nodes.len();if n==0||n>1024||out>=n{return Err(Error::Invalid)}
 let mut live=[false;1024];live[out]=true;
 for i in (0..n).rev(){if live[i]{if let Node::Add(a,b)|Node::Mul(a,b)=nodes[i]{for r in [a as usize,b as usize]{if r>=i{return Err(Error::Invalid)}live[r]=true;}}}}
 let mut map=[0u32;1024];let mut result=Vec::new();result.try_reserve_exact(live[..n].iter().filter(|&&x|x).count()).map_err(|_|Error::Budget)?;
 for (i,node) in nodes.iter().enumerate(){if live[i]{map[i]=result.len() as u32;result.push(match *node{Node::Const(v)=>Node::Const(v),Node::Add(a,b)=>Node::Add(map[a as usize],map[b as usize]),Node::Mul(a,b)=>Node::Mul(map[a as usize],map[b as usize])});}}
 Ok((result,map[out] as usize))
}

// Exact keys, deterministic bounded open addressing. No probabilistic equality.
#[derive(Clone,Copy,PartialEq,Eq)]
struct Key(u32,u32,u32);
fn cse(nodes:&[Node],out:usize)->Result<(Vec<Node>,usize),Error>{
 let n=nodes.len();if n==0||n>1024||out>=n{return Err(Error::Invalid)}
 let capacity=(n*2).next_power_of_two();let mask=capacity-1;
 let mut table=Vec::new();table.try_reserve_exact(capacity).map_err(|_|Error::Budget)?;table.resize(capacity,None::<(Key,u32)>);
 let mut map=Vec::new();map.try_reserve_exact(n).map_err(|_|Error::Budget)?;map.resize(n,0u32);
 let mut result=Vec::new();result.try_reserve_exact(n).map_err(|_|Error::Budget)?;
 for (i,node) in nodes.iter().enumerate(){
  let key=match *node{Node::Const(v)=>Key(1,v,0),Node::Add(a,b)|Node::Mul(a,b)=>{if a as usize>=i||b as usize>=i{return Err(Error::Invalid)}let a=map[a as usize];let b=map[b as usize];Key(if matches!(node,Node::Add(..)){2}else{3},a.min(b),a.max(b))}};
  let mut h=(key.0.wrapping_mul(0x9e3779b1)^key.1.wrapping_mul(0x85ebca6b)^key.2.wrapping_mul(0xc2b2ae35)) as usize & mask;
  loop {match table[h]{Some((k,j)) if k==key=>{map[i]=j;break},Some(_)=>h=(h+1)&mask,None=>{let j=result.len() as u32;table[h]=Some((key,j));map[i]=j;result.push(match key{Key(1,v,_)=>Node::Const(v),Key(2,a,b)=>Node::Add(a,b),Key(_,a,b)=>Node::Mul(a,b)});break}}}
 }
 Ok((result,map[out] as usize))
}
