#![forbid(unsafe_code)]
use lmrgb_matrix::{Matrix,Pixel};use lmrgb_regions::{Region,Kind};
fn main(){let mut m=Matrix::new(5,1,15).unwrap();for(i,p)in [[1,10,0],[1,20,0],[2,2,1],[1,3,0],[3,2,1]].into_iter().enumerate(){m.set(i,0,Pixel(p[0],p[1],p[2])).unwrap();}let p=lmrgb_format::encode(&m,39).unwrap();let r=Region{id:7,kind:Kind::Code,x:0,y:0,w:5,h:1,budget:15};let b=lmrgb_cpu::compile(&p,&[r],7,5,4,15,101).unwrap();std::fs::write(std::env::args_os().nth(1).expect("output"),&b).unwrap();println!("B012_NATIVE_BYTES: {}",b.len());}
