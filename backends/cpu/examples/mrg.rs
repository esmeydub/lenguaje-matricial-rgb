#![forbid(unsafe_code)]
#[path="b015i1_native/mod.rs"]
mod b015i1_native;
mod b015i2_semantic;
mod b015i4_verify;
use b015i2_semantic::{Program,Node};
mod b015i5_grammar;
use lmrgb_regions::{Directory,Kind,Region};

use std::{io::{Read,Write},os::unix::fs::{OpenOptionsExt,PermissionsExt},path::Path};
#[derive(Debug,PartialEq,Eq)]
enum Error { Format, Region, Budget, Program }
fn compile(profile:u32,input:&[u8],regions:&[Region],id:u32,max_bytes:usize,max_elf:usize)->Result<Vec<u8>,Error>{
 let m=lmrgb_format::decode(input,max_bytes).map_err(|_|Error::Format)?;
 let (w,h)=m.dimensions();
 let d=Directory::new(w,h,regions,1024,max_bytes).map_err(|_|Error::Region)?;
 let r=d.regions().iter().find(|r|r.id==id&&r.kind==Kind::Code).ok_or(Error::Region)?;
 let n=r.w.checked_mul(r.h).ok_or(Error::Budget)?;
 if !(3..=3074).contains(&n){return Err(Error::Budget)}
 let mut p=Vec::new();p.try_reserve_exact(n).map_err(|_|Error::Budget)?;
 for y in 0..r.h {for x in 0..r.w {let i=d.resolve(id,Kind::Code,x,y).map_err(|_|Error::Region)?;let b=m.bytes().get(i..i+3).ok_or(Error::Region)?;p.push([b[0],b[1],b[2]]);}}
 if profile==2 {
 let (nodes,out,inputs)=b015i5_grammar::decode(&p).map_err(|_|Error::Program)?;
 if inputs!=2 || nodes.len()>256 {return Err(Error::Program)}
 p.clear();
 for node in nodes {p.push(match node {Node::Input(k)=>[4,k,0],Node::Const(x) if x<=65535=>[1,(x>>8) as u8,x as u8],Node::Add(a,b)=>[2,a as u8,b as u8],Node::Mul(a,b)=>[3,a as u8,b as u8],Node::Sub(a,b)=>[5,a as u8,b as u8],Node::Div(a,b)=>[6,a as u8,b as u8],_=>return Err(Error::Program)});}
 p.push([7,out as u8,0]);
 }
 Program::dynamic(&p).map_err(|_|Error::Program)?;
 b015i1_native::registers(&p,max_elf).map_err(|_|Error::Program)
}
fn crc(b:&[u8])->u32 {let mut c=!0u32;for &x in b {c^=u32::from(x);for _ in 0..8 {c=(c>>1)^ (0xedb88320 & 0u32.wrapping_sub(c&1));}} !c}
fn compile_mrg(b:&[u8],max_bytes:usize,max_elf:usize)->Result<Vec<u8>,Error>{
 if b.len()<40 || b.len()>4136 || &b[..8]!=b"MRG00001" {return Err(Error::Format)}
 let word=|i:usize|u32::from_le_bytes(b[i..i+4].try_into().unwrap());
 if !matches!(word(8),1|2) || word(32) as usize!=b.len()-40 || crc(&b[..b.len()-4])!=word(b.len()-4){return Err(Error::Format)}
 let (w,h)=(word(24) as usize,word(28) as usize);
 let budget=w.checked_mul(h).and_then(|n|n.checked_mul(3)).ok_or(Error::Budget)?;
 let r=Region{id:word(12),kind:Kind::Code,x:word(16) as usize,y:word(20) as usize,w,h,budget};
 compile(word(8),&b[36..b.len()-4],&[r],word(12),max_bytes,max_elf)
}

fn load(path:&str,limit:usize)->Result<Vec<u8>,String>{
 let f=std::fs::File::open(path).map_err(|e|e.to_string())?;
 if !f.metadata().map_err(|e|e.to_string())?.is_file(){return Err("not a regular file".into())}
 let mut b=Vec::new();b.try_reserve_exact(limit+1).map_err(|_|"allocation")?;
 f.take((limit+1) as u64).read_to_end(&mut b).map_err(|e|e.to_string())?;
 if b.len()>limit{return Err("file budget exceeded".into())}Ok(b)
}
fn checked(path:&str)->Result<(Vec<u8>,Vec<u8>),String>{
 let b=load(path,4136)?;let elf=compile_mrg(&b,4096,16384).map_err(|e|format!("MRG: {e:?}"))?;
 b015i4_verify::verify(&elf).map_err(|_|"native verification failed")?;Ok((b,elf))
}
fn publish(path:&str,b:&[u8])->Result<(),String>{
 let dest=Path::new(path);let parent=dest.parent().filter(|p|!p.as_os_str().is_empty()).unwrap_or(Path::new("."));
 let temp=parent.join(format!(".mrg-{}.tmp",std::process::id()));
 let mut f=std::fs::OpenOptions::new().write(true).create_new(true).mode(0o600).open(&temp).map_err(|e|e.to_string())?;
 let result=(||{f.write_all(b)?;f.set_permissions(std::fs::Permissions::from_mode(0o700))?;f.sync_all()?;std::fs::hard_link(&temp,dest)?;Ok::<(),std::io::Error>(())})();
 let cleanup=std::fs::remove_file(&temp);result.map_err(|e|e.to_string())?;cleanup.map_err(|e|e.to_string())?;Ok(())
}
fn cli()->Result<(),String>{let a:Vec<String>=std::env::args().skip(1).collect();match a.as_slice(){
 [cmd,p] if cmd=="check"=>{checked(p)?;println!("MRG_CHECK: PASS");},
 [cmd,p] if cmd=="inspect"=>{let(b,e)=checked(p)?;println!("MRG profile={} source_bytes={} elf_bytes={}",b[8],b.len(),e.len());},
 [cmd,p] if cmd=="verify"=>{let b=load(p,16384)?;b015i4_verify::verify(&b).map_err(|_|"native verification failed")?;println!("MRG_VERIFY: PASS");},
 [cmd,p,flag,out] if cmd=="compile"&&flag=="-o"=>{let(_,e)=checked(p)?;publish(out,&e)?;println!("MRG_COMPILE: PASS");},
 _=>return Err("usage: mrg check FILE | inspect FILE | compile FILE -o OUTPUT | verify ELF".into())}Ok(())}
fn main(){if let Err(e)=cli(){eprintln!("{e}");std::process::exit(1)}}
