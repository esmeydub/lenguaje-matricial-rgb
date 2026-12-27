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

// Register indices map to ECX, EDX, ESI, EDI, R8D, R9D, R10D, R11D.
// Stack slots are reused only after the closed lifetime ends.
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
enum Location { Reg(usize), Stack(usize) }
fn allocate(nodes:&[Node],out:usize)->Result<Vec<Location>,Error>{
 let (last,_)=analyze(nodes,out)?;
 let mut owners=[None::<usize>;8]; let mut slots:Vec<usize>=Vec::new();slots.try_reserve_exact(nodes.len()).map_err(|_|Error::Allocation)?;
 let mut plan=Vec::new();plan.try_reserve_exact(nodes.len()).map_err(|_|Error::Allocation)?;
 for i in 0..nodes.len(){
  for owner in &mut owners {if owner.is_some_and(|r|last[r]<i){*owner=None;}}
  if let Some(r)=owners.iter().position(Option::is_none){owners[r]=Some(i);plan.push(Location::Reg(r));}
  else {let r=if let Some(r)=slots.iter().position(|&owner|last[owner]<i){slots[r]=i;r}else{slots.push(i);slots.len()-1};plan.push(Location::Stack(r));}
 }
 Ok(plan)
}
fn verify(nodes:&[Node],out:usize,plan:&[Location]){
 let (last,_)=oracle(nodes,out);assert_eq!(plan.len(),nodes.len());
 let peak=(0..nodes.len()).map(|i|(0..=i).filter(|&j|matches!(plan[j],Location::Stack(_))&&last[j]>=i).count()).max().unwrap();
 let slots=plan.iter().filter_map(|x|if let Location::Stack(r)=x{Some(r+1)}else{None}).max().unwrap_or(0);assert_eq!(slots,peak);
 for i in 0..plan.len(){
  match plan[i]{Location::Reg(r)=>assert!(r<8),Location::Stack(r)=>assert!(r<nodes.len())}
  for j in 0..i {if plan[i]==plan[j]{assert!(last[j]<i);}}
  if matches!(plan[i],Location::Stack(_)){for r in 0..8{assert!((0..i).any(|j|plan[j]==Location::Reg(r)&&last[j]>=i));}}
 }
}
fn main(){use Node::*;
 let a=[Const(10),Const(20),Add(0,1),Const(3),Mul(2,3)];
 assert_eq!(allocate(&a,4).unwrap(),vec![Location::Reg(0),Location::Reg(1),Location::Reg(2),Location::Reg(0),Location::Reg(1)]);
 assert_eq!(allocate(&[Add(0,0)],0),Err(Error::Reference));assert_eq!(allocate(&[],0),Err(Error::Bounds));
 let mut pressure=vec![Const(0);9];for i in 1..9{pressure.push(Add(if i==1{0}else{(8+i-1) as u32},i as u32));}let p=allocate(&pressure,16).unwrap();verify(&pressure,16,&p);assert_eq!(p[8],Location::Stack(0));
 let mut slot_total=0usize;let mut frame_total=0usize;let mut old_frame=0usize;let mut seed=0x524742u64;let(mut total,mut registers,mut spills,mut digest)=(0usize,0usize,0usize,0xcbf29ce484222325u64);
 for i in 0..10000{let n=if i%100==0{1024}else{1+(next(&mut seed)%64) as usize};let mut nodes=Vec::new();for j in 0..n{nodes.push(if j==0||next(&mut seed)%4==0{Const(0)}else{let a=next(&mut seed)%j as u32;let b=next(&mut seed)%j as u32;if j%2==0{Add(a,b)}else{Mul(a,b)}});}let out=next(&mut seed) as usize%n;
 let p=allocate(&nodes,out).unwrap();verify(&nodes,out,&p);assert_eq!(p,allocate(&nodes,out).unwrap());total+=n;let slots=p.iter().filter_map(|x|if let Location::Stack(r)=x{Some(r+1)}else{None}).max().unwrap_or(0);slot_total+=slots;frame_total+=(slots*4+15)/16*16;old_frame+=(n*4+15)/16*16;
 for x in p{let v=match x{Location::Reg(r)=>{registers+=1;r},Location::Stack(r)=>{spills+=1;8+r}};digest=(digest^v as u64).wrapping_mul(1099511628211);}}
 assert_eq!(total,423772);assert_eq!(registers+spills,total);assert_eq!(registers,227912);assert_eq!(spills,195860);assert!(slot_total<spills);
 println!("B015D_CASES: 10000 PASS\nB015D_NODES: {total}\nB015D_REGISTER_VALUES: {registers}\nB015D_STACK_VALUES: {spills}\nB015D_STACK_SLOTS: {slot_total}\nB015D_FRAME_BYTES: {frame_total}\nB015D_BASE_FRAME_BYTES: {old_frame}\nB015D_DIGEST: {digest:016x}");
}
