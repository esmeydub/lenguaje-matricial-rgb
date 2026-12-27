#![forbid(unsafe_code)]
use lmrgb_grammar::Node;
#[derive(Debug,PartialEq,Eq)]
pub enum Error { Invalid, Reference, Range, Budget }
const MAX:u32=0xffffff;
fn word(v:u32)->[u8;3]{[(v>>16) as u8,(v>>8) as u8,v as u8]}
fn val(p:[u8;3])->u32{(p[0] as u32)<<16|(p[1] as u32)<<8|p[2] as u32}
// Local backward distances 1..255; zero is escape to absolute RGB24.
fn operand(i:u32,a:u32)->Result<(u8,Option<[u8;3]>),Error>{
 if a>=i{return Err(Error::Reference)} if a>MAX{return Err(Error::Range)}
 let d=i-a; Ok(if d<=255{(d as u8,None)}else{(0,Some(word(a)))})
}
fn record(i:u32,n:Node)->Result<([[u8;3];3],usize),Error>{
 let mut r=[[0;3];3];let mut len=1;
 match n {Node::Const(v)=>{if v>MAX{return Err(Error::Range)} if v<=255{r[0]=[1,v as u8,0]}else{r[0]=[129,0,0];r[1]=word(v);len=2}},
 Node::Add(a,b)|Node::Mul(a,b)=>{let (x,e)=operand(i,a)?;let(y,f)=operand(i,b)?;r[0]=[if matches!(n,Node::Add(..)){2}else{3},x,y];for p in [e,f].into_iter().flatten(){r[len]=p;len+=1;}}} Ok((r,len))
}
pub fn encode(nodes:&[Node],limit:usize)->Result<Vec<[u8;3]>,Error>{
 if nodes.len()>MAX as usize+1{return Err(Error::Range)}
 let mut size=0usize;for(i,&n)in nodes.iter().enumerate(){size=size.checked_add(record(i as u32,n)?.1).ok_or(Error::Budget)?;if size>limit{return Err(Error::Budget)}}
 let mut out=Vec::new();out.try_reserve_exact(size).map_err(|_|Error::Budget)?;
 for(i,&n)in nodes.iter().enumerate(){let(r,l)=record(i as u32,n)?;out.extend_from_slice(&r[..l]);}Ok(out)
}
fn next(p:&[[u8;3]],pos:&mut usize)->Result<[u8;3],Error>{let v=*p.get(*pos).ok_or(Error::Invalid)?;*pos+=1;Ok(v)}
fn reference(i:u32,d:u8,p:&[[u8;3]],pos:&mut usize)->Result<u32,Error>{if d!=0{return i.checked_sub(d as u32).ok_or(Error::Reference)}let a=val(next(p,pos)?);if a>=i{return Err(Error::Reference)}if i-a<=255{return Err(Error::Invalid)}Ok(a)}
pub fn decode(p:&[[u8;3]],count:usize,limit:usize)->Result<Vec<Node>,Error>{
 if count>limit||count>MAX as usize+1{return Err(Error::Budget)}if count>p.len()||p.len()>count.saturating_mul(3){return Err(Error::Invalid)}
 let mut out=Vec::new();out.try_reserve_exact(count).map_err(|_|Error::Budget)?;let mut pos=0;
 for i in 0..count{let [op,g,b]=next(p,&mut pos)?;let n=match op{1 if b==0=>Node::Const(g as u32),129 if g==0&&b==0=>{let v=val(next(p,&mut pos)?);if v<=255{return Err(Error::Invalid)}Node::Const(v)},2|3=>{let a=reference(i as u32,g,p,&mut pos)?;let b=reference(i as u32,b,p,&mut pos)?;if op==2{Node::Add(a,b)}else{Node::Mul(a,b)}},_=>return Err(Error::Invalid)};out.push(n);}
 if pos!=p.len(){return Err(Error::Invalid)}Ok(out)
}
#[cfg(test)]mod tests{use super::*;
#[test]fn boundaries(){let mut n=vec![Node::Const(0);256];n.push(Node::Add(1,0));n.push(Node::Const(MAX));let e=encode(&n,1000).unwrap();assert_eq!(e.len(),260);assert_eq!(decode(&e,n.len(),n.len()).unwrap(),n);assert_eq!(encode(&n,259),Err(Error::Budget));}
#[test]fn malformed(){assert!(decode(&[[2,1,1]],1,1).is_err());assert!(decode(&[[129,0,0],[0,0,1]],1,1).is_err());assert!(decode(&[[1,0,0],[2,0,1],[0,0,0]],2,2).is_err());assert!(decode(&[[1,0,0],[1,0,0]],1,1).is_err());assert!(decode(&[[129,0,0]],1,1).is_err());assert!(decode(&[[1,0,0]],1,0).is_err());}
}
