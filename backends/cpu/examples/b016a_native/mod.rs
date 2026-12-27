use super::b016a_semantic::{Program,Node};
pub(super) fn registers(p:&Program,budget:usize)->Result<Vec<u8>,()> {
 let nodes=p.nodes(); let n=nodes.len(); let ret=p.output();
 if p.inputs()!=2 || n>256 || nodes.iter().any(|v|matches!(v,Node::Const(x) if *x>65535)){return Err(())}
 let mut last=[0usize;256]; let mut slots=[0usize;256]; let mut ends=[0usize;256];
 for i in 0..n {last[i]=i;}
 for (i,&v) in nodes.iter().enumerate().skip(2) {if let Node::Add(a,b)|Node::Mul(a,b)|Node::Sub(a,b)|Node::Div(a,b)=v {last[a]=i;last[b]=i;}}
 last[ret]=n;
 let mut count=0usize;
 for i in 0..n {let k=(0..count).find(|&k|ends[k]<i).unwrap_or(count);if k==count {count+=1;}slots[i]=k;ends[k]=last[i];}
 // Independent pairwise check of closed live intervals.
 for i in 0..n {for j in i+1..n {if slots[i]==slots[j] && last[i]>=j {return Err(())}}}
 let frame=(16+4*count.saturating_sub(6)+15)&!15;
 let mut code=Vec::new();code.try_reserve_exact(16384).map_err(|_|())?;
 let mut patches=Vec::new();patches.try_reserve_exact(1024).map_err(|_|())?;
 fn branch(c:&mut Vec<u8>,p:&mut Vec<(usize,u8)>,op:u8,target:u8){c.extend([0x0f,op]);p.push((c.len(),target));c.extend([0;4]);}
 fn slot(c:&mut Vec<u8>,op:&[u8],i:usize){
  if i<6 {let r=i as u8;match op[0] {0x89=>c.extend([0x41,0x89,0xc0+r]),0x8b=>{let dst=if op[1]==0x84{0}else{1};c.extend([0x41,0x8b,0xc0+8*dst+r]);},_=>unreachable!()}}
  else {c.extend_from_slice(op);c.extend_from_slice(&((16+4*(i-6)) as u32).to_le_bytes());}
 }

 // Adaptive frame; r8d-r13d live only between I/O syscalls.
 code.extend([0x48,0x81,0xec]);code.extend_from_slice(&(frame as u32).to_le_bytes());code.extend([0x48,0x89,0xe6,0xba,6,0,0,0]);
 let read=code.len();code.extend([0x31,0xc0,0x31,0xff,0x0f,5,0x48,0x83,0xf8,0xfc]);branch(&mut code,&mut patches,0x84,3);code.extend([0x48,0x85,0xc0]);branch(&mut code,&mut patches,0x8e,1);code.extend([0x48,1,0xc6,0x48,0x29,0xc2]);branch(&mut code,&mut patches,0x85,3);
 code.extend([0x8b,4,0x24,0x25,255,255,255,0]);slot(&mut code,&[0x89,0x84,0x24],slots[0]);
 code.extend([0x0f,0xb7,0x44,0x24,3,0x0f,0xb6,0x54,0x24,5,0xc1,0xe2,16,0x09,0xd0]);slot(&mut code,&[0x89,0x84,0x24],slots[1]);
 for (i,&v) in nodes.iter().enumerate().skip(2){if let Node::Const(x)=v {code.push(0xb8);code.extend_from_slice(&x.to_le_bytes());}else{let (a,b)=match v{Node::Add(a,b)|Node::Mul(a,b)|Node::Sub(a,b)|Node::Div(a,b)=>(a,b),_=>return Err(())};slot(&mut code,&[0x8b,0x84,0x24],slots[a]);slot(&mut code,&[0x8b,0x8c,0x24],slots[b]);match v{Node::Add(..)=>code.extend([1,0xc8]),Node::Mul(..)=>code.extend([0x48,0x0f,0xaf,0xc1]),Node::Sub(..)=>{code.extend([0x29,0xc8]);branch(&mut code,&mut patches,0x82,2);},Node::Div(..)=>{code.extend([0x85,0xc9]);branch(&mut code,&mut patches,0x84,2);code.extend([0x31,0xd2,0xf7,0xf1]);},_=>return Err(())}code.extend([0x48,0x3d,255,255,255,0]);branch(&mut code,&mut patches,0x87,2);}slot(&mut code,&[0x89,0x84,0x24],slots[i]);}
 slot(&mut code,&[0x8b,0x84,0x24],slots[ret]);code.extend([0x89,4,0x24,0x48,0x89,0xe6,0xba,3,0,0,0]);let write=code.len();code.extend([0xb8,1,0,0,0,0xbf,1,0,0,0,0x0f,5,0x48,0x83,0xf8,0xfc]);branch(&mut code,&mut patches,0x84,4);code.extend([0x48,0x85,0xc0]);branch(&mut code,&mut patches,0x8e,1);code.extend([0x48,1,0xc6,0x48,0x29,0xc2]);branch(&mut code,&mut patches,0x85,4);
 code.extend([0x31,0xff,0xb8,60,0,0,0,0x0f,5]);let io=code.len();code.extend([0xbf,1,0,0,0,0xb8,60,0,0,0,0x0f,5]);let ar=code.len();code.extend([0xbf,2,0,0,0,0xb8,60,0,0,0,0x0f,5]);
 for (at,t) in patches {let dest=match t{1=>io,2=>ar,3=>read,4=>write,_=>return Err(())};let delta=i32::try_from(dest as i64-at as i64-4).map_err(|_|())?;code[at..at+4].copy_from_slice(&delta.to_le_bytes());}
 let size=176+code.len(); if size>budget{return Err(())}
 let mut b=Vec::new();b.try_reserve_exact(size).map_err(|_|())?;b.resize(176,0);
 fn w(b:&mut[u8],i:usize,v:u64,n:usize){b[i..i+n].copy_from_slice(&v.to_le_bytes()[..n]);}
 b[..7].copy_from_slice(&[127,69,76,70,2,1,1]);w(&mut b,16,2,2);w(&mut b,18,62,2);w(&mut b,20,1,4);w(&mut b,24,0x4000b0,8);w(&mut b,32,64,8);w(&mut b,52,64,2);w(&mut b,54,56,2);w(&mut b,56,2,2);w(&mut b,64,1,4);w(&mut b,68,5,4);w(&mut b,80,0x400000,8);w(&mut b,88,0x400000,8);w(&mut b,96,size as u64,8);w(&mut b,104,size as u64,8);w(&mut b,112,4096,8);w(&mut b,120,0x6474e551,4);w(&mut b,124,6,4);w(&mut b,168,16,8);b.extend_from_slice(&code);Ok(b)
}
