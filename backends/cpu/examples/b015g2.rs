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
use std::{fs,time::Instant};
fn next(s:&mut u64)->u32{*s=s.wrapping_mul(6364136223846793005).wrapping_add(1);(*s>>32) as u32}
fn constant(p:&mut Vec<[u8;3]>,v:u32){if v<=255{p.push([1,v as u8,0])}else{p.push([129,0,0]);p.push([(v>>16) as u8,(v>>8) as u8,v as u8]);}}
fn source(p:&[[u8;3]])->(Vec<u8>,Region){let n=p.len();let mut m=Matrix::new(n,1,n*3).unwrap();for(i,v)in p.iter().enumerate(){m.set(i,0,Pixel(v[0],v[1],v[2])).unwrap();}(lmrgb_format::encode(&m,24+n*3).unwrap(),Region{id:7,kind:Kind::Code,x:0,y:0,w:n,h:1,budget:n*3})}
fn main(){let dir=std::path::PathBuf::from(std::env::args_os().nth(1).unwrap());let mut seed=0x524742u64;let mut c=String::new();let mut rust=String::from("#![forbid(unsafe_code)]\n");let mut expected=String::new();let mut elapsed=0u128;let mut bytes=0;let mut count=0;
for i in 0..10000{let n=3+(next(&mut seed)%62) as usize;let mut p=Vec::new();let mut expr=Vec::<String>::new();let mut v=Vec::<u32>::new();for j in 0..n{if j<2||next(&mut seed)%4==0{let x=if i%7==0{next(&mut seed)&0xffffff}else{next(&mut seed)%256};constant(&mut p,x);v.push(x);expr.push(format!("{x}"));}else{let a=next(&mut seed) as usize%j;let b=next(&mut seed) as usize%j;let mul=next(&mut seed)%2==0;let z=if mul{v[a] as u64*v[b] as u64}else{v[a] as u64+v[b] as u64};if z>0xffffff{constant(&mut p,0);v.push(0);expr.push("0".into());}else{p.push([if mul{3}else{2},(j-a) as u8,(j-b) as u8]);v.push(z as u32);expr.push(format!("v{a} {} v{b}",if mul{"*"}else{"+"}));}}}let out=if i%3==0{next(&mut seed) as usize%n}else{n-1};let(src,r)=source(&p);if i%100!=0{continue;}let t=Instant::now();let elf=b015g_elf::compile(4,&src,&[r],7,n,out,p.len()*3,65536).unwrap();elapsed+=t.elapsed().as_nanos();bytes+=elf.len()-229;fs::write(dir.join(format!("rgb{count}")),elf).unwrap();c+=&format!("unsigned f{count}(void) {{\n");rust+=&format!("#[inline(never)] pub fn f{count}()->u32 {{\n");for(j,e)in expr.iter().enumerate(){c+=&format!("unsigned v{j}={e};\n");rust+=&format!("let v{j}:u32={e};\n");}c+=&format!("return v{out};\n}}\n");rust+=&format!("v{out}\n}}\n");expected+=&format!("{}\n",v[out]);count+=1;}assert_eq!(count,100);fs::write(dir.join("ref.c"),c).unwrap();fs::write(dir.join("ref.rs"),rust).unwrap();fs::write(dir.join("expected"),expected).unwrap();println!("RGB_FUNCTION_BYTES={bytes} RGB_INTERNAL_NS={elapsed}");}
