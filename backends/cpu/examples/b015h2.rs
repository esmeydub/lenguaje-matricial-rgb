#![forbid(unsafe_code)]
use std::{io::Write,process::{Command,Stdio},os::unix::fs::PermissionsExt};
// Experimental H2 profile: [4,0,0], [4,1,0], [op,0,1].
fn compile(pixels:&[[u8;3]],budget:usize)->Result<Vec<u8>,()> {
 if pixels.len()!=3 || pixels[0]!=[4,0,0] || pixels[1]!=[4,1,0] || pixels[2][1..]!=[0,1] {return Err(())}
 let code:&[u8]=match pixels[2][0] {
 2=>&[72, 131, 236, 16, 72, 137, 230, 186, 6, 0, 0, 0, 49, 192, 49, 255, 15, 5, 72, 131, 248, 252, 116, 244, 72, 133, 192, 126, 87, 72, 1, 198, 72, 41, 194, 117, 231, 139, 4, 36, 37, 255, 255, 255, 0, 15, 183, 76, 36, 3, 15, 182, 84, 36, 5, 193, 226, 16, 9, 209, 1, 200, 72, 61, 255, 255, 255, 0, 119, 53, 137, 4, 36, 72, 137, 230, 186, 3, 0, 0, 0, 184, 1, 0, 0, 0, 191, 1, 0, 0, 0, 15, 5, 72, 131, 248, 252, 116, 238, 72, 133, 192, 126, 12, 72, 1, 198, 72, 41, 194, 117, 225, 49, 255, 235, 12, 191, 1, 0, 0, 0, 235, 5, 191, 2, 0, 0, 0, 184, 60, 0, 0, 0, 15, 5],
 5=>&[72, 131, 236, 16, 72, 137, 230, 186, 6, 0, 0, 0, 49, 192, 49, 255, 15, 5, 72, 131, 248, 252, 116, 244, 72, 133, 192, 126, 89, 72, 1, 198, 72, 41, 194, 117, 231, 139, 4, 36, 37, 255, 255, 255, 0, 15, 183, 76, 36, 3, 15, 182, 84, 36, 5, 193, 226, 16, 9, 209, 41, 200, 114, 61, 72, 61, 255, 255, 255, 0, 119, 53, 137, 4, 36, 72, 137, 230, 186, 3, 0, 0, 0, 184, 1, 0, 0, 0, 191, 1, 0, 0, 0, 15, 5, 72, 131, 248, 252, 116, 238, 72, 133, 192, 126, 12, 72, 1, 198, 72, 41, 194, 117, 225, 49, 255, 235, 12, 191, 1, 0, 0, 0, 235, 5, 191, 2, 0, 0, 0, 184, 60, 0, 0, 0, 15, 5],
 3=>&[72, 131, 236, 16, 72, 137, 230, 186, 6, 0, 0, 0, 49, 192, 49, 255, 15, 5, 72, 131, 248, 252, 116, 244, 72, 133, 192, 126, 89, 72, 1, 198, 72, 41, 194, 117, 231, 139, 4, 36, 37, 255, 255, 255, 0, 15, 183, 76, 36, 3, 15, 182, 84, 36, 5, 193, 226, 16, 9, 209, 72, 15, 175, 193, 72, 61, 255, 255, 255, 0, 119, 53, 137, 4, 36, 72, 137, 230, 186, 3, 0, 0, 0, 184, 1, 0, 0, 0, 191, 1, 0, 0, 0, 15, 5, 72, 131, 248, 252, 116, 238, 72, 133, 192, 126, 12, 72, 1, 198, 72, 41, 194, 117, 225, 49, 255, 235, 12, 191, 1, 0, 0, 0, 235, 5, 191, 2, 0, 0, 0, 184, 60, 0, 0, 0, 15, 5],
 6=>&[72, 131, 236, 16, 72, 137, 230, 186, 6, 0, 0, 0, 49, 192, 49, 255, 15, 5, 72, 131, 248, 252, 116, 244, 72, 133, 192, 126, 93, 72, 1, 198, 72, 41, 194, 117, 231, 139, 4, 36, 37, 255, 255, 255, 0, 15, 183, 76, 36, 3, 15, 182, 84, 36, 5, 193, 226, 16, 9, 209, 133, 201, 116, 65, 49, 210, 247, 241, 72, 61, 255, 255, 255, 0, 119, 53, 137, 4, 36, 72, 137, 230, 186, 3, 0, 0, 0, 184, 1, 0, 0, 0, 191, 1, 0, 0, 0, 15, 5, 72, 131, 248, 252, 116, 238, 72, 133, 192, 126, 12, 72, 1, 198, 72, 41, 194, 117, 225, 49, 255, 235, 12, 191, 1, 0, 0, 0, 235, 5, 191, 2, 0, 0, 0, 184, 60, 0, 0, 0, 15, 5],
 _=>return Err(())};
 let size=176+code.len(); if size>budget{return Err(())}
 let mut b=Vec::new();b.try_reserve_exact(size).map_err(|_|())?;b.resize(176,0);
 fn w(b:&mut[u8],i:usize,v:u64,n:usize){b[i..i+n].copy_from_slice(&v.to_le_bytes()[..n]);}
 b[..7].copy_from_slice(&[127,69,76,70,2,1,1]);w(&mut b,16,2,2);w(&mut b,18,62,2);w(&mut b,20,1,4);w(&mut b,24,0x4000b0,8);w(&mut b,32,64,8);w(&mut b,52,64,2);w(&mut b,54,56,2);w(&mut b,56,2,2);w(&mut b,64,1,4);w(&mut b,68,5,4);w(&mut b,80,0x400000,8);w(&mut b,88,0x400000,8);w(&mut b,96,size as u64,8);w(&mut b,104,size as u64,8);w(&mut b,112,4096,8);w(&mut b,120,0x6474e551,4);w(&mut b,124,6,4);w(&mut b,168,16,8);b.extend_from_slice(code);Ok(b)
}

fn run(p:&str,input:&[u8])->std::process::Output {
 let mut c=Command::new("timeout").args(["5",p]).stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::piped()).spawn().unwrap();
 c.stdin.take().unwrap().write_all(input).unwrap();c.wait_with_output().unwrap()
}
fn main(){
 let prefix=std::env::args().nth(1).unwrap();let mut valid=0;let mut rejected=0;let mut truncated=0;let mut seed=12345u32;
 for op in [2u8,5,3,6] {
 let pixels=[[4,0,0],[4,1,0],[op,0,1]];let elf=compile(&pixels,4096).unwrap();assert_eq!(elf,compile(&pixels,4096).unwrap());assert!(compile(&pixels,elf.len()-1).is_err());
 let p=format!("{prefix}.{op}");std::fs::write(&p,&elf).unwrap();std::fs::set_permissions(&p,std::fs::Permissions::from_mode(0o700)).unwrap();
 for i in 0..1000 {seed=seed.wrapping_mul(1664525).wrapping_add(1013904223);let a=seed&0xffffff;seed=seed.wrapping_mul(1664525).wrapping_add(1013904223);let b=seed&0xffffff;
 let (a,b)=match i {0=>(0,0),1=>(0xffffff,1),2=>(0xffffff,0xffffff),3=>(1,2),4=>(4095,4097),5=>(4096,4096),6=>(0xffffff,0),_ if i%3==0=>(a&255,b&255),_=>(a,b)};
 let expected=match op {2=>Some(a as u64+b as u64),5=>(a as u64).checked_sub(b as u64),3=>Some(a as u64*b as u64),6=>(a as u64).checked_div(b as u64),_=>unreachable!()}.filter(|v|*v<=0xffffff);
 let mut input=Vec::new();input.extend_from_slice(&a.to_le_bytes()[..3]);input.extend_from_slice(&b.to_le_bytes()[..3]);let o=run(&p,&input);assert!(o.stderr.is_empty());match expected {Some(v)=>{assert!(o.status.success());assert_eq!(o.stdout,&v.to_le_bytes()[..3]);valid+=1},None=>{assert_eq!(o.status.code(),Some(2));assert!(o.stdout.is_empty());rejected+=1}}
 }
 for n in 0..6 {let o=run(&p,&[0;6][..n]);assert_eq!(o.status.code(),Some(1));assert!(o.stdout.is_empty());truncated+=1;}
 println!("B015H2_OP {op} ELF_BYTES={}",elf.len());
 }
 assert!(compile(&[],4096).is_err());assert!(compile(&[[4,0,0],[4,1,0],[255,0,1]],4096).is_err());assert!(compile(&[[4,0,0],[4,1,0],[2,1,1]],4096).is_err());assert_eq!(valid+rejected,4000);assert_eq!(truncated,24);
 println!("B015H2: PASS valid={valid} arithmetic_reject={rejected} truncated={truncated} compile_reject=7");
}
