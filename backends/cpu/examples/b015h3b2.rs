#![forbid(unsafe_code)]
use std::{io::Write,process::{Command,Stdio},os::unix::fs::PermissionsExt};
fn optimized(p:&[[u8;3]],budget:usize)->Result<Vec<u8>,()> {
 if p.len()<3 || p.len()>257 || p[0]!=[4,0,0] || p[1]!=[4,1,0] {return Err(())}
 let n=p.len()-1; let ret=p[n]; if ret[0]!=7 || ret[2]!=0 || ret[1] as usize>=n{return Err(())}
 for (i,&[op,a,b]) in p[..n].iter().enumerate().skip(2){match op {1=>{},2|3|5|6 if (a as usize)<i && (b as usize)<i=>{},_=>return Err(())}}
 let mut last=[0usize;256]; let mut slots=[0usize;256]; let mut ends=[0usize;256];
 for i in 0..n {last[i]=i;}
 for (i,&[op,a,b]) in p[..n].iter().enumerate().skip(2) {if op!=1 {last[a as usize]=i;last[b as usize]=i;}}
 last[ret[1] as usize]=n;
 let mut count=0usize;
 for i in 0..n {let k=(0..count).find(|&k|ends[k]<i).unwrap_or(count);if k==count {count+=1;}slots[i]=k;ends[k]=last[i];}
 // Independent pairwise check of closed live intervals.
 for i in 0..n {for j in i+1..n {if slots[i]==slots[j] && last[i]>=j {return Err(())}}}
 let frame=(16+4*count+15)&!15;
 let mut code=Vec::new();code.try_reserve_exact(16384).map_err(|_|())?;
 let mut patches=Vec::new();patches.try_reserve_exact(1024).map_err(|_|())?;
 fn branch(c:&mut Vec<u8>,p:&mut Vec<(usize,u8)>,op:u8,target:u8){c.extend([0x0f,op]);p.push((c.len(),target));c.extend([0;4]);}
 fn slot(c:&mut Vec<u8>,op:&[u8],i:usize){c.extend_from_slice(op);c.extend_from_slice(&((16+4*i) as u32).to_le_bytes());}
 // Fixed frame 1040 bytes; first 16 bytes are I/O scratch.
 code.extend([0x48,0x81,0xec]);code.extend_from_slice(&(frame as u32).to_le_bytes());code.extend([0x48,0x89,0xe6,0xba,6,0,0,0]);
 let read=code.len();code.extend([0x31,0xc0,0x31,0xff,0x0f,5,0x48,0x83,0xf8,0xfc]);branch(&mut code,&mut patches,0x84,3);code.extend([0x48,0x85,0xc0]);branch(&mut code,&mut patches,0x8e,1);code.extend([0x48,1,0xc6,0x48,0x29,0xc2]);branch(&mut code,&mut patches,0x85,3);
 code.extend([0x8b,4,0x24,0x25,255,255,255,0]);slot(&mut code,&[0x89,0x84,0x24],slots[0]);
 code.extend([0x0f,0xb7,0x44,0x24,3,0x0f,0xb6,0x54,0x24,5,0xc1,0xe2,16,0x09,0xd0]);slot(&mut code,&[0x89,0x84,0x24],slots[1]);
 for (i,&[op,a,b]) in p[..n].iter().enumerate().skip(2){if op==1 {code.push(0xb8);code.extend_from_slice(&((a as u32)*256+b as u32).to_le_bytes());}else{slot(&mut code,&[0x8b,0x84,0x24],slots[a as usize]);slot(&mut code,&[0x8b,0x8c,0x24],slots[b as usize]);match op{2=>code.extend([1,0xc8]),3=>code.extend([0x48,0x0f,0xaf,0xc1]),5=>{code.extend([0x29,0xc8]);branch(&mut code,&mut patches,0x82,2);},6=>{code.extend([0x85,0xc9]);branch(&mut code,&mut patches,0x84,2);code.extend([0x31,0xd2,0xf7,0xf1]);},_=>return Err(())}code.extend([0x48,0x3d,255,255,255,0]);branch(&mut code,&mut patches,0x87,2);}slot(&mut code,&[0x89,0x84,0x24],slots[i]);}
 slot(&mut code,&[0x8b,0x84,0x24],slots[ret[1] as usize]);code.extend([0x89,4,0x24,0x48,0x89,0xe6,0xba,3,0,0,0]);let write=code.len();code.extend([0xb8,1,0,0,0,0xbf,1,0,0,0,0x0f,5,0x48,0x83,0xf8,0xfc]);branch(&mut code,&mut patches,0x84,4);code.extend([0x48,0x85,0xc0]);branch(&mut code,&mut patches,0x8e,1);code.extend([0x48,1,0xc6,0x48,0x29,0xc2]);branch(&mut code,&mut patches,0x85,4);
 code.extend([0x31,0xff,0xb8,60,0,0,0,0x0f,5]);let io=code.len();code.extend([0xbf,1,0,0,0,0xb8,60,0,0,0,0x0f,5]);let ar=code.len();code.extend([0xbf,2,0,0,0,0xb8,60,0,0,0,0x0f,5]);
 for (at,t) in patches {let dest=match t{1=>io,2=>ar,3=>read,4=>write,_=>return Err(())};let delta=i32::try_from(dest as i64-at as i64-4).map_err(|_|())?;code[at..at+4].copy_from_slice(&delta.to_le_bytes());}
 let size=176+code.len(); if size>budget{return Err(())}
 let mut b=Vec::new();b.try_reserve_exact(size).map_err(|_|())?;b.resize(176,0);
 fn w(b:&mut[u8],i:usize,v:u64,n:usize){b[i..i+n].copy_from_slice(&v.to_le_bytes()[..n]);}
 b[..7].copy_from_slice(&[127,69,76,70,2,1,1]);w(&mut b,16,2,2);w(&mut b,18,62,2);w(&mut b,20,1,4);w(&mut b,24,0x4000b0,8);w(&mut b,32,64,8);w(&mut b,52,64,2);w(&mut b,54,56,2);w(&mut b,56,2,2);w(&mut b,64,1,4);w(&mut b,68,5,4);w(&mut b,80,0x400000,8);w(&mut b,88,0x400000,8);w(&mut b,96,size as u64,8);w(&mut b,104,size as u64,8);w(&mut b,112,4096,8);w(&mut b,120,0x6474e551,4);w(&mut b,124,6,4);w(&mut b,168,16,8);b.extend_from_slice(&code);Ok(b)
}


fn registers(p:&[[u8;3]],budget:usize)->Result<Vec<u8>,()> {
 if p.len()<3 || p.len()>257 || p[0]!=[4,0,0] || p[1]!=[4,1,0] {return Err(())}
 let n=p.len()-1; let ret=p[n]; if ret[0]!=7 || ret[2]!=0 || ret[1] as usize>=n{return Err(())}
 for (i,&[op,a,b]) in p[..n].iter().enumerate().skip(2){match op {1=>{},2|3|5|6 if (a as usize)<i && (b as usize)<i=>{},_=>return Err(())}}
 let mut last=[0usize;256]; let mut slots=[0usize;256]; let mut ends=[0usize;256];
 for i in 0..n {last[i]=i;}
 for (i,&[op,a,b]) in p[..n].iter().enumerate().skip(2) {if op!=1 {last[a as usize]=i;last[b as usize]=i;}}
 last[ret[1] as usize]=n;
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
 for (i,&[op,a,b]) in p[..n].iter().enumerate().skip(2){if op==1 {code.push(0xb8);code.extend_from_slice(&((a as u32)*256+b as u32).to_le_bytes());}else{slot(&mut code,&[0x8b,0x84,0x24],slots[a as usize]);slot(&mut code,&[0x8b,0x8c,0x24],slots[b as usize]);match op{2=>code.extend([1,0xc8]),3=>code.extend([0x48,0x0f,0xaf,0xc1]),5=>{code.extend([0x29,0xc8]);branch(&mut code,&mut patches,0x82,2);},6=>{code.extend([0x85,0xc9]);branch(&mut code,&mut patches,0x84,2);code.extend([0x31,0xd2,0xf7,0xf1]);},_=>return Err(())}code.extend([0x48,0x3d,255,255,255,0]);branch(&mut code,&mut patches,0x87,2);}slot(&mut code,&[0x89,0x84,0x24],slots[i]);}
 slot(&mut code,&[0x8b,0x84,0x24],slots[ret[1] as usize]);code.extend([0x89,4,0x24,0x48,0x89,0xe6,0xba,3,0,0,0]);let write=code.len();code.extend([0xb8,1,0,0,0,0xbf,1,0,0,0,0x0f,5,0x48,0x83,0xf8,0xfc]);branch(&mut code,&mut patches,0x84,4);code.extend([0x48,0x85,0xc0]);branch(&mut code,&mut patches,0x8e,1);code.extend([0x48,1,0xc6,0x48,0x29,0xc2]);branch(&mut code,&mut patches,0x85,4);
 code.extend([0x31,0xff,0xb8,60,0,0,0,0x0f,5]);let io=code.len();code.extend([0xbf,1,0,0,0,0xb8,60,0,0,0,0x0f,5]);let ar=code.len();code.extend([0xbf,2,0,0,0,0xb8,60,0,0,0,0x0f,5]);
 for (at,t) in patches {let dest=match t{1=>io,2=>ar,3=>read,4=>write,_=>return Err(())};let delta=i32::try_from(dest as i64-at as i64-4).map_err(|_|())?;code[at..at+4].copy_from_slice(&delta.to_le_bytes());}
 let size=176+code.len(); if size>budget{return Err(())}
 let mut b=Vec::new();b.try_reserve_exact(size).map_err(|_|())?;b.resize(176,0);
 fn w(b:&mut[u8],i:usize,v:u64,n:usize){b[i..i+n].copy_from_slice(&v.to_le_bytes()[..n]);}
 b[..7].copy_from_slice(&[127,69,76,70,2,1,1]);w(&mut b,16,2,2);w(&mut b,18,62,2);w(&mut b,20,1,4);w(&mut b,24,0x4000b0,8);w(&mut b,32,64,8);w(&mut b,52,64,2);w(&mut b,54,56,2);w(&mut b,56,2,2);w(&mut b,64,1,4);w(&mut b,68,5,4);w(&mut b,80,0x400000,8);w(&mut b,88,0x400000,8);w(&mut b,96,size as u64,8);w(&mut b,104,size as u64,8);w(&mut b,112,4096,8);w(&mut b,120,0x6474e551,4);w(&mut b,124,6,4);w(&mut b,168,16,8);b.extend_from_slice(&code);Ok(b)
}


fn run(p:&str,input:&[u8])->std::process::Output {
 let mut c=Command::new("timeout").args(["5",p]).stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::piped()).spawn().unwrap();
 c.stdin.take().unwrap().write_all(input).unwrap();c.wait_with_output().unwrap()
}
fn oracle(p:&[[u8;3]],a:u32,b:u32)->Option<u64>{let mut v=vec![a as u64,b as u64];for &[op,x,y] in &p[2..p.len()-1]{let z=if op==1 {x as u64*256+y as u64}else{let (a,b)=(v[x as usize],v[y as usize]);match op{2=>a+b,3=>a*b,5=>a.checked_sub(b)?,6=>a.checked_div(b)?,_=>return None}};if z>0xffffff{return None}v.push(z);}Some(v[p.last()?[1] as usize])}
fn main(){let prefix=std::env::args().nth(1).unwrap();let mut seed=12345u32;let mut next=||{seed=seed.wrapping_mul(1664525).wrapping_add(1013904223);seed};let mut base_bytes=0usize;let mut new_bytes=0usize;let mut frames=0usize;let mut baseline_frames=0usize;let mut good=0;let mut bad=0;let mut digest=0xcbf29ce484222325u64;
 for i in 0..1000 {let mut p=vec![[4,0,0],[4,1,0]];let n=if i%100==0{256}else{3+(next()%30) as usize};for j in 2..n{let op=[1,2,3,5,6][(next()%5) as usize];p.push(if op==1{[1,(next()%256) as u8,(next()%256) as u8]}else{[op,(next()%j as u32) as u8,(next()%j as u32) as u8]});}p.push([7,(next()%n as u32) as u8,0]);let base=optimized(&p,16384).unwrap();let elf=registers(&p,16384).unwrap();assert_eq!(elf,registers(&p,16384).unwrap());assert!(registers(&p,elf.len()-1).is_err());let frame=u32::from_le_bytes(elf[179..183].try_into().unwrap()) as usize;assert!(frame<=1040 && frame%16==0);frames+=frame;base_bytes+=base.len();new_bytes+=elf.len();baseline_frames+=u32::from_le_bytes(base[179..183].try_into().unwrap()) as usize;assert!(frame<=u32::from_le_bytes(base[179..183].try_into().unwrap()) as usize);let bp=format!("{prefix}.base");std::fs::write(&bp,&base).unwrap();std::fs::set_permissions(&bp,std::fs::Permissions::from_mode(0o700)).unwrap();for &b in &elf{digest=(digest^b as u64).wrapping_mul(0x100000001b3);}std::fs::write(&prefix,&elf).unwrap();std::fs::set_permissions(&prefix,std::fs::Permissions::from_mode(0o700)).unwrap();for k in 0..4{let mask=if k%2==0{255}else{0xffffff};let a=next()&mask;let b=next()&mask;let mut input=Vec::new();input.extend(&a.to_le_bytes()[..3]);input.extend(&b.to_le_bytes()[..3]);let o=run(&prefix,&input);let old=run(&bp,&input);assert_eq!(o.status,old.status);assert_eq!(o.stdout,old.stdout);assert_eq!(o.stderr,old.stderr);assert!(o.stderr.is_empty());match oracle(&p,a,b){Some(v)=>{assert!(o.status.success());assert_eq!(o.stdout,&v.to_le_bytes()[..3]);good+=1},None=>{assert_eq!(o.status.code(),Some(2));assert!(o.stdout.is_empty());bad+=1}}}}
 let p=[[4,0,0],[4,1,0],[2,0,1],[1,0,3],[3,2,3],[7,4,0]];let elf=registers(&p,16384).unwrap();std::fs::write(&prefix,&elf).unwrap();let o=run(&prefix,&[10,0,0,20,0,0]);assert!(o.status.success());assert_eq!(o.stdout,[90,0,0]);for n in 0..6{let o=run(&prefix,&[0;6][..n]);assert_eq!(o.status.code(),Some(1));assert!(o.stdout.is_empty());}let mut invalid=p;invalid[2]=[2,2,0];assert!(registers(&invalid,16384).is_err());invalid=p;invalid[5]=[7,5,0];assert!(registers(&invalid,16384).is_err());assert!(registers(&[],16384).is_err());let mut chain=vec![[4,0,0],[4,1,0]];for i in 2..256 {chain.push([2,(i-1) as u8,0]);}chain.push([7,255,0]);let z=registers(&chain,16384).unwrap();assert_eq!(u32::from_le_bytes(z[179..183].try_into().unwrap()),16);std::fs::write(&prefix,&z).unwrap();let o=run(&prefix,&[1,0,0,2,0,0]);assert!(o.status.success());assert_eq!(o.stdout,[0,1,0]);let mut pressure=vec![[4,0,0],[4,1,0]];for i in 0..12 {pressure.push([1,0,i+1]);}pressure.push([2,2,3]);for i in 4..14 {pressure.push([2,(pressure.len()-1) as u8,i]);}pressure.push([7,(pressure.len()-1) as u8,0]);let z=registers(&pressure,16384).unwrap();assert!(u32::from_le_bytes(z[179..183].try_into().unwrap())>16);std::fs::write(&prefix,&z).unwrap();let o=run(&prefix,&[0;6]);assert!(o.status.success());assert_eq!(o.stdout,[78,0,0]);let dead=[[4,0,0],[4,1,0],[6,0,1],[7,0,0]];let z=registers(&dead,16384).unwrap();std::fs::write(&prefix,&z).unwrap();let o=run(&prefix,&[1,0,0,0,0,0]);assert_eq!(o.status.code(),Some(2));assert!(o.stdout.is_empty());std::fs::write(&prefix,&elf).unwrap();assert_eq!(good+bad,4000);println!("B015H3B2: PASS valid={good} arithmetic_reject={bad} digest={digest:016x} sample_elf={} sample=90 frames={frames} baseline_frames={baseline_frames} bytes={new_bytes} baseline_bytes={base_bytes}",elf.len());}
