#![forbid(unsafe_code)]
#[path="b015i1_native/mod.rs"]
mod b015i1_native;
mod b015i2_semantic;
mod b015i4_verify;
use b015i2_semantic::{Program,Node};
use lmrgb_regions::{Directory,Kind,Region};
use lmrgb_matrix::{Matrix,Pixel};
use std::{io::Write,process::{Command,Stdio},os::unix::fs::PermissionsExt};
#[derive(Debug,PartialEq,Eq)]
enum Error { Format, Region, Budget, Program }
fn compile(input:&[u8],regions:&[Region],id:u32,max_bytes:usize,max_elf:usize)->Result<Vec<u8>,Error>{
 let m=lmrgb_format::decode(input,max_bytes).map_err(|_|Error::Format)?;
 let (w,h)=m.dimensions();
 let d=Directory::new(w,h,regions,1024,max_bytes).map_err(|_|Error::Region)?;
 let r=d.regions().iter().find(|r|r.id==id&&r.kind==Kind::Code).ok_or(Error::Region)?;
 let n=r.w.checked_mul(r.h).ok_or(Error::Budget)?;
 if !(3..=257).contains(&n){return Err(Error::Budget)}
 let mut p=Vec::new();p.try_reserve_exact(n).map_err(|_|Error::Budget)?;
 for y in 0..r.h {for x in 0..r.w {let i=d.resolve(id,Kind::Code,x,y).map_err(|_|Error::Region)?;let b=m.bytes().get(i..i+3).ok_or(Error::Region)?;p.push([b[0],b[1],b[2]]);}}
 Program::dynamic(&p).map_err(|_|Error::Program)?;
 b015i1_native::registers(&p,max_elf).map_err(|_|Error::Program)
}
fn crc(b:&[u8])->u32 {let mut c=!0u32;for &x in b {c^=u32::from(x);for _ in 0..8 {c=(c>>1)^ (0xedb88320 & 0u32.wrapping_sub(c&1));}} !c}
fn pack(matrix:&[u8],r:&Region)->Result<Vec<u8>,Error>{
 if r.kind!=Kind::Code || matrix.len()>4096 {return Err(Error::Budget)}
 let mut b=Vec::new();b.try_reserve_exact(40+matrix.len()).map_err(|_|Error::Budget)?;
 b.extend(b"MRG00001");
 for v in [1usize,r.id as usize,r.x,r.y,r.w,r.h,matrix.len()] {b.extend(u32::try_from(v).map_err(|_|Error::Budget)?.to_le_bytes());}
 b.extend(matrix);let c=crc(&b);b.extend(c.to_le_bytes());Ok(b)
}
fn compile_mrg(b:&[u8],max_bytes:usize,max_elf:usize)->Result<Vec<u8>,Error>{
 if b.len()<40 || b.len()>4136 || &b[..8]!=b"MRG00001" {return Err(Error::Format)}
 let word=|i:usize|u32::from_le_bytes(b[i..i+4].try_into().unwrap());
 if word(8)!=1 || word(32) as usize!=b.len()-40 || crc(&b[..b.len()-4])!=word(b.len()-4){return Err(Error::Format)}
 let (w,h)=(word(24) as usize,word(28) as usize);
 let budget=w.checked_mul(h).and_then(|n|n.checked_mul(3)).ok_or(Error::Budget)?;
 let r=Region{id:word(12),kind:Kind::Code,x:word(16) as usize,y:word(20) as usize,w,h,budget};
 compile(&b[36..b.len()-4],&[r],word(12),max_bytes,max_elf)
}
fn run(p:&str,input:&[u8])->std::process::Output {
 let mut c=Command::new("timeout").args(["5",p]).stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::piped()).spawn().unwrap();
 c.stdin.take().unwrap().write_all(input).unwrap();c.wait_with_output().unwrap()
}
fn oracle(p:&[[u8;3]],a:u32,b:u32)->Option<u64>{let mut v=vec![a as u64,b as u64];for &[op,x,y] in &p[2..p.len()-1]{let z=if op==1 {x as u64*256+y as u64}else{let (a,b)=(v[x as usize],v[y as usize]);match op{2=>a+b,3=>a*b,5=>a.checked_sub(b)?,6=>a.checked_div(b)?,_=>return None}};if z>0xffffff{return None}v.push(z);}Some(v[p.last()?[1] as usize])}
fn main(){
 let path=std::env::args().nth(1).unwrap();
 use lmrgb_grammar::Node as G;
 assert_eq!(Program::closed(&[G::Const(10),G::Const(20),G::Add(0,1),G::Const(3),G::Mul(2,3)],4).unwrap().evaluate(&[]),Ok(90));
 assert!(Program::closed(&[G::Const(0xffffff),G::Const(1),G::Add(0,1)],0).unwrap().evaluate(&[]).is_err());
 assert!(Program::new(&[Node::Add(0,0)],0,0).is_err());
 assert!(Program::new(&[Node::Const(0x1000000)],0,0).is_err());
 assert!(Program::dynamic(&[[4,0,0],[4,1,0],[7,2,0]]).is_err());
 assert!(Program::dynamic(&[[4,0,0],[4,1,0],[6,0,1],[7,0,0]]).unwrap().evaluate(&[1,0]).is_err());
 let mut seed=12345u32;let mut next=||{seed=seed.wrapping_mul(1664525).wrapping_add(1013904223);seed};
 let mut good=0;let mut bad=0;
 for i in 0..1000 {let mut p=vec![[4,0,0],[4,1,0]];let n=if i%100==0{256}else{3+(next()%30) as usize};for j in 2..n{let op=[1,2,3,5,6][(next()%5) as usize];p.push(if op==1{[1,(next()%256) as u8,(next()%256) as u8]}else{[op,(next()%j as u32) as u8,(next()%j as u32) as u8]});}p.push([7,(next()%n as u32) as u8,0]);
 let mut m=Matrix::new(p.len()+2,3,(p.len()+2)*9).unwrap();for (x,&[a,b,c]) in p.iter().enumerate(){m.set(x+1,1,Pixel(a,b,c)).unwrap();}
 let budget=(p.len()+2)*9;let input=lmrgb_format::encode(&m,budget+24).unwrap();let r=Region{id:7,kind:Kind::Code,x:1,y:1,w:p.len(),h:1,budget:p.len()*3};
 let sem=Program::dynamic(&p).unwrap();let mrg=pack(&input,&r).unwrap();let elf=compile_mrg(&mrg,budget,16384).unwrap();assert_eq!(elf,compile(&input,&[r.clone()],7,budget,16384).unwrap()); std::fs::write(format!("{path}.mrg"),&mrg).unwrap(); assert!(compile_mrg(&mrg[..mrg.len()-1],budget,16384).is_err()); let mut corrupt=mrg.clone();corrupt[36]^=1;assert!(compile_mrg(&corrupt,budget,16384).is_err()); let mut extra=mrg.clone();extra.push(0);assert!(compile_mrg(&extra,budget,16384).is_err()); assert!(compile_mrg(&mrg,budget,elf.len()-1).is_err());assert_eq!(elf,b015i1_native::registers(&p,16384).unwrap());
 assert!(compile(&input[..input.len()-1],&[r.clone()],7,budget,16384).is_err());assert!(compile(&input,&[r.clone()],8,budget,16384).is_err());assert!(compile(&input,&[r.clone()],7,budget,elf.len()-1).is_err());assert!(compile(&input,&[r.clone(),Region{id:8,..r.clone()}],7,budget,16384).is_err());
 b015i4_verify::verify(&elf).unwrap(); for offset in [0,24,68,124,176,179,elf.len()-1] {let mut x=elf.clone();x[offset]^=if offset==179 {1} else {0x80};assert!(b015i4_verify::verify(&x).is_err(),"mutation offset={offset}");} assert!(b015i4_verify::verify(&elf[..elf.len()-1]).is_err()); std::fs::write(&path,&elf).unwrap();std::fs::set_permissions(&path,std::fs::Permissions::from_mode(0o700)).unwrap();
 for k in 0..4 {let mask=if k%2==0{255}else{0xffffff};let a=next()&mask;let b=next()&mask;let mut data=Vec::new();data.extend(&a.to_le_bytes()[..3]);data.extend(&b.to_le_bytes()[..3]);let o=run(&path,&data);assert!(o.stderr.is_empty());let expected=oracle(&p,a,b);assert_eq!(sem.evaluate(&[a,b]).ok().map(u64::from),expected);match expected{Some(v)=>{assert!(o.status.success());assert_eq!(o.stdout,&v.to_le_bytes()[..3]);good+=1},None=>{assert_eq!(o.status.code(),Some(2));assert!(o.stdout.is_empty());bad+=1}}}
 }assert_eq!((good,bad),(510,3490));println!("B015I4: PASS verified=1000 elf_reject=8000 valid={good} arithmetic_reject={bad} structural_reject=8000");
}
