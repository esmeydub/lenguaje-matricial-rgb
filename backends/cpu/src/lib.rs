#![forbid(unsafe_code)]
use lmrgb_grammar::Node;
use lmrgb_regions::{Region,Kind,Directory};
#[derive(Debug,PartialEq,Eq)]
pub enum Error { Invalid, Budget, Semantic }
// SysV AMD64 leaf function: no arguments, U24 result in EAX.
// Every node owns a distinct four-byte stack slot. No calls or external addresses.
pub fn compile(input:&[u8],regions:&[Region],id:u32,count:usize,output:usize,max_bytes:usize,max_code:usize)->Result<Vec<u8>,Error>{
 if count==0||count>1024{return Err(Error::Budget)}
 lmrgb_integration::evaluate(input,regions,id,count,output,max_bytes,1024).map_err(|_|Error::Semantic)?;
 let m=lmrgb_format::decode(input,max_bytes).map_err(|_|Error::Invalid)?;
 let (w,h)=m.dimensions();let d=Directory::new(w,h,regions,1024,max_bytes).map_err(|_|Error::Invalid)?;
 let r=d.regions().iter().find(|r|r.id==id&&r.kind==Kind::Code).ok_or(Error::Invalid)?;
 let size=r.w.checked_mul(r.h).ok_or(Error::Budget)?;
 if size>count*3{return Err(Error::Invalid)}
 let mut pixels=Vec::new();pixels.try_reserve_exact(size).map_err(|_|Error::Budget)?;
 for y in 0..r.h{for x in 0..r.w{let i=d.resolve(id,Kind::Code,x,y).map_err(|_|Error::Invalid)?;let p=m.bytes().get(i..i+3).ok_or(Error::Invalid)?;pixels.push([p[0],p[1],p[2]]);}}
 let nodes=lmrgb_regional::decode(&pixels,count,1024).map_err(|_|Error::Invalid)?;
 emit(&nodes,output,max_code)
}
fn slot(i:usize)->[u8;4]{((i*4) as u32).to_le_bytes()}
fn emit(nodes:&[Node],output:usize,max_code:usize)->Result<Vec<u8>,Error>{
 if nodes.is_empty()||nodes.len()>1024||output>=nodes.len(){return Err(Error::Invalid)}
 let mut size=22usize;for n in nodes{size+=match n{Node::Const(_)=>12,Node::Add(..)=>21,Node::Mul(..)=>22};}
 if size>max_code{return Err(Error::Budget)}
 let mut b=Vec::new();b.try_reserve_exact(size).map_err(|_|Error::Budget)?;
 let frame=((nodes.len()*4+15)&!15) as u32;
 b.extend([0x48,0x81,0xec]);b.extend(frame.to_le_bytes());
 for (i,n) in nodes.iter().enumerate(){match *n{
 Node::Const(v)=>{b.push(0xb8);b.extend(v.to_le_bytes());},
 Node::Add(a,c)|Node::Mul(a,c)=>{if a as usize>=i||c as usize>=i{return Err(Error::Invalid)}b.extend([0x8b,0x84,0x24]);b.extend(slot(a as usize));if matches!(n,Node::Add(..)){b.extend([0x03,0x84,0x24]);}else{b.extend([0x0f,0xaf,0x84,0x24]);}b.extend(slot(c as usize));}
 }b.extend([0x89,0x84,0x24]);b.extend(slot(i));}
 b.extend([0x8b,0x84,0x24]);b.extend(slot(output));b.extend([0x48,0x81,0xc4]);b.extend(frame.to_le_bytes());b.push(0xc3);
 if b.len()!=size{return Err(Error::Invalid)}Ok(b)
}
#[cfg(test)]mod tests{use super::*;use lmrgb_matrix::{Matrix,Pixel};
 fn program(p:&[[u8;3]])->(Vec<u8>,Region){let mut m=Matrix::new(p.len(),1,p.len()*3).unwrap();for(i,v)in p.iter().enumerate(){m.set(i,0,Pixel(v[0],v[1],v[2])).unwrap();} (lmrgb_format::encode(&m,24+p.len()*3).unwrap(),Region{id:7,kind:Kind::Code,x:0,y:0,w:p.len(),h:1,budget:p.len()*3})}
 #[test]fn native_bytes(){let(p,r)=program(&[[1,10,0],[1,20,0],[2,2,1],[1,3,0],[3,2,1]]);let b=compile(&p,&[r],7,5,4,15,101).unwrap();assert_eq!(b.len(),101);assert_eq!(&b[..7],&[0x48,0x81,0xec,32,0,0,0]);assert_eq!(b.last(),Some(&0xc3));assert_eq!(compile(&p,&[r],7,5,4,15,100),Err(Error::Budget));assert_eq!(compile(&p,&[r],7,5,4,15,101).unwrap(),b);}
 #[test]fn rejects(){let(p,r)=program(&[[129,0,0],[255,255,255],[1,1,0],[2,2,1]]);assert_eq!(compile(&p,&[r],7,3,2,12,1000),Err(Error::Semantic));assert_eq!(compile(&p,&[r],7,3,3,12,1000),Err(Error::Semantic));}
}
