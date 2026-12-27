#![forbid(unsafe_code)]
mod b015i1_native;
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
 b015i1_native::registers(&p,max_elf).map_err(|_|Error::Program)
}
fn run(p:&str,input:&[u8])->std::process::Output {
 let mut c=Command::new("timeout").args(["5",p]).stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::piped()).spawn().unwrap();
 c.stdin.take().unwrap().write_all(input).unwrap();c.wait_with_output().unwrap()
}
fn oracle(p:&[[u8;3]],a:u32,b:u32)->Option<u64>{let mut v=vec![a as u64,b as u64];for &[op,x,y] in &p[2..p.len()-1]{let z=if op==1 {x as u64*256+y as u64}else{let (a,b)=(v[x as usize],v[y as usize]);match op{2=>a+b,3=>a*b,5=>a.checked_sub(b)?,6=>a.checked_div(b)?,_=>return None}};if z>0xffffff{return None}v.push(z);}Some(v[p.last()?[1] as usize])}
fn main(){
 let path=std::env::args().nth(1).unwrap();
 let mut seed=12345u32;let mut next=||{seed=seed.wrapping_mul(1664525).wrapping_add(1013904223);seed};
 let mut good=0;let mut bad=0;
 for i in 0..1000 {let mut p=vec![[4,0,0],[4,1,0]];let n=if i%100==0{256}else{3+(next()%30) as usize};for j in 2..n{let op=[1,2,3,5,6][(next()%5) as usize];p.push(if op==1{[1,(next()%256) as u8,(next()%256) as u8]}else{[op,(next()%j as u32) as u8,(next()%j as u32) as u8]});}p.push([7,(next()%n as u32) as u8,0]);
 let mut m=Matrix::new(p.len()+2,3,(p.len()+2)*9).unwrap();for (x,&[a,b,c]) in p.iter().enumerate(){m.set(x+1,1,Pixel(a,b,c)).unwrap();}
 let budget=(p.len()+2)*9;let input=lmrgb_format::encode(&m,budget+24).unwrap();let r=Region{id:7,kind:Kind::Code,x:1,y:1,w:p.len(),h:1,budget:p.len()*3};
 let elf=compile(&input,&[r.clone()],7,budget,16384).unwrap();assert_eq!(elf,b015i1_native::registers(&p,16384).unwrap());
 assert!(compile(&input[..input.len()-1],&[r.clone()],7,budget,16384).is_err());assert!(compile(&input,&[r.clone()],8,budget,16384).is_err());assert!(compile(&input,&[r.clone()],7,budget,elf.len()-1).is_err());assert!(compile(&input,&[r.clone(),Region{id:8,..r.clone()}],7,budget,16384).is_err());
 std::fs::write(&path,&elf).unwrap();std::fs::set_permissions(&path,std::fs::Permissions::from_mode(0o700)).unwrap();
 for k in 0..4 {let mask=if k%2==0{255}else{0xffffff};let a=next()&mask;let b=next()&mask;let mut data=Vec::new();data.extend(&a.to_le_bytes()[..3]);data.extend(&b.to_le_bytes()[..3]);let o=run(&path,&data);assert!(o.stderr.is_empty());match oracle(&p,a,b){Some(v)=>{assert!(o.status.success());assert_eq!(o.stdout,&v.to_le_bytes()[..3]);good+=1},None=>{assert_eq!(o.status.code(),Some(2));assert!(o.stdout.is_empty());bad+=1}}}
 }assert_eq!((good,bad),(510,3490));println!("B015I1: PASS valid={good} arithmetic_reject={bad} structural_reject=4000");
}
