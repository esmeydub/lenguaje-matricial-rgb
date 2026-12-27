#![forbid(unsafe_code)]
use std::{io::Write,process::{Command,Stdio},os::unix::fs::PermissionsExt};
// Experimental profile: one RGB pixel [4,0,0] = input U24 from stdin.
fn compile(pixel:[u8;3],budget:usize)->Result<Vec<u8>,()> {
 if pixel != [4,0,0] {return Err(())}
 // Read exactly three bytes, retry short reads; reject EOF/errors.
 // Then write exactly three bytes, retry short writes; exit 0 or 1.
 let code:[u8;92]=[72,131,236,16,72,137,230,186,3,0,0,0,49,192,49,255,15,5,72,131,248,252,116,244,72,133,192,126,51,72,1,198,72,41,194,117,231,72,137,230,186,3,0,0,0,184,1,0,0,0,191,1,0,0,0,15,5,72,131,248,252,116,238,72,133,192,126,12,72,1,198,72,41,194,117,225,49,255,235,5,191,1,0,0,0,184,60,0,0,0,15,5];
 let size=176+code.len(); if size>budget{return Err(())}
 let mut b=Vec::new();b.try_reserve_exact(size).map_err(|_|())?;b.resize(176,0);
 fn w(b:&mut[u8],i:usize,v:u64,n:usize){b[i..i+n].copy_from_slice(&v.to_le_bytes()[..n]);}
 b[..7].copy_from_slice(&[127,69,76,70,2,1,1]);w(&mut b,16,2,2);w(&mut b,18,62,2);w(&mut b,20,1,4);w(&mut b,24,0x4000b0,8);w(&mut b,32,64,8);w(&mut b,52,64,2);w(&mut b,54,56,2);w(&mut b,56,2,2);w(&mut b,64,1,4);w(&mut b,68,5,4);w(&mut b,80,0x400000,8);w(&mut b,88,0x400000,8);w(&mut b,96,size as u64,8);w(&mut b,104,size as u64,8);w(&mut b,112,4096,8);w(&mut b,120,0x6474e551,4);w(&mut b,124,6,4);w(&mut b,168,16,8);b.extend(code);Ok(b)
}
fn main(){let p=std::env::args().nth(1).unwrap();let elf=compile([4,0,0],4096).unwrap();assert_eq!(elf,compile([4,0,0],4096).unwrap());assert!(compile([4,0,1],4096).is_err());assert!(compile([1,0,0],4096).is_err());assert!(compile([4,0,0],elf.len()-1).is_err());std::fs::write(&p,&elf).unwrap();std::fs::set_permissions(&p,std::fs::Permissions::from_mode(0o700)).unwrap();let mut seed=12345u32;for i in 0..1000 {seed=seed.wrapping_mul(1664525).wrapping_add(1013904223);let v=match i{0=>0,1=>0xffffff,_=>seed&0xffffff};let bytes=v.to_le_bytes();let mut c=Command::new("timeout").args(["5",&p]).stdin(Stdio::piped()).stdout(Stdio::piped()).spawn().unwrap();c.stdin.take().unwrap().write_all(&bytes[..3]).unwrap();let o=c.wait_with_output().unwrap();assert!(o.status.success());assert_eq!(o.stdout,&bytes[..3]);}for n in 0..3{let mut c=Command::new("timeout").args(["5",&p]).stdin(Stdio::piped()).stdout(Stdio::piped()).spawn().unwrap();c.stdin.take().unwrap().write_all(&[1,2][..n]).unwrap();let o=c.wait_with_output().unwrap();assert_eq!(o.status.code(),Some(1));assert!(o.stdout.is_empty());}println!("B015H1: PASS valid=1000 truncated=3 compile_reject=3 ELF_BYTES={}",elf.len());}
