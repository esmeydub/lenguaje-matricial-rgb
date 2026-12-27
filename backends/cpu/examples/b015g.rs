#![forbid(unsafe_code)]
#[allow(dead_code)]
mod b015a_impl;
#[allow(dead_code)]
mod b015e3_impl;
#[allow(dead_code)]
mod b015f1_impl;
#[allow(dead_code)]
mod b015f2r_impl;
#[allow(dead_code)]
mod b015f3_impl;
mod b015g_elf;
use lmrgb_matrix::{Matrix,Pixel};
use lmrgb_regions::{Region,Kind};
use std::{fs,process::Command,time::Instant,os::unix::fs::PermissionsExt};
fn next(s:&mut u64)->u32{*s=s.wrapping_mul(6364136223846793005).wrapping_add(1);(*s>>32) as u32}
fn constant(p:&mut Vec<[u8;3]>,v:u32){if v<=255{p.push([1,v as u8,0])}else{p.push([129,0,0]);p.push([(v>>16) as u8,(v>>8) as u8,v as u8]);}}
fn source(p:&[[u8;3]])->(Vec<u8>,Region){let n=p.len();let mut m=Matrix::new(n,1,n*3).unwrap();for(i,v)in p.iter().enumerate(){m.set(i,0,Pixel(v[0],v[1],v[2])).unwrap();}(lmrgb_format::encode(&m,24+n*3).unwrap(),Region{id:7,kind:Kind::Code,x:0,y:0,w:n,h:1,budget:n*3})}
fn main(){let dir=std::path::PathBuf::from(std::env::args_os().nth(1).unwrap());let path=dir.join("b015g-program");let mut seed=0x524742u64;let mut times:[Vec<u128>;5]=std::array::from_fn(|_|Vec::new());let mut sizes=[0usize;5];let mut digest=[0xcbf29ce484222325u64;5];
for i in 0..10000{let n=3+(next(&mut seed)%62) as usize;let mut p=Vec::new();let mut v=Vec::<u32>::new();for j in 0..n{if j<2||next(&mut seed)%4==0{let x=if i%7==0{next(&mut seed)&0xffffff}else{next(&mut seed)%256};constant(&mut p,x);v.push(x);}else{let a=next(&mut seed) as usize%j;let b=next(&mut seed) as usize%j;let mul=next(&mut seed)%2==0;let z=if mul{v[a] as u64*v[b] as u64}else{v[a] as u64+v[b] as u64};if z>0xffffff{constant(&mut p,0);v.push(0);}else{p.push([if mul{3}else{2},(j-a) as u8,(j-b) as u8]);v.push(z as u32);}}}let out=if i%3==0{next(&mut seed) as usize%n}else{n-1};let(src,r)=source(&p);for k in 0..5{let m=(i+k)%5;let t=Instant::now();let elf=b015g_elf::compile(m,&src,&[r.clone()],7,n,out,p.len()*3,65536).unwrap();times[m].push(t.elapsed().as_nanos());assert_eq!(elf,b015g_elf::compile(m,&src,&[r.clone()],7,n,out,p.len()*3,65536).unwrap());sizes[m]+=elf.len();for &b in &elf{digest[m]=(digest[m]^b as u64).wrapping_mul(1099511628211);}fs::write(&path,&elf).unwrap();fs::set_permissions(&path,fs::Permissions::from_mode(0o700)).unwrap();let result=Command::new("timeout").arg("5").arg(&path).output().unwrap();assert!(result.status.success());assert_eq!(result.stdout,&v[out].to_le_bytes()[..3]);assert!(result.stderr.is_empty());}}
for i in 0..1000{let mut p=Vec::new();constant(&mut p,0xffffff-i);constant(&mut p,i+1);p.push([2,2,1]);let(s,r)=source(&p);for m in 0..5{assert!(b015g_elf::compile(m,&s,&[r.clone()],7,3,2,p.len()*3,65536).is_err());}let(s,r)=source(&[[1,7,0],[2,2,1]]);for m in 0..5{assert!(b015g_elf::compile(m,&s,&[r.clone()],7,2,0,6,65536).is_err());}let(mut s,r)=source(&[[1,7,0]]);s.pop();for m in 0..5{assert!(b015g_elf::compile(m,&s,&[r.clone()],7,1,0,3,65536).is_err());}}
assert_eq!(sizes,[8422451,5665150,2563294,2557091,2350000]);for m in 0..5{times[m].sort_unstable();println!("B015G_NS {m} p50={} p95={} p99={}",times[m][5000],times[m][9500],times[m][9900]);println!("B015G_ARTIFACT {m} bytes={} digest={:016x}",sizes[m],digest[m]);}fs::remove_file(path).unwrap();println!("B015G_CASES: 65000 PASS");}
