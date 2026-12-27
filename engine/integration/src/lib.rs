#![forbid(unsafe_code)]
use lmrgb_regions::{Directory,Kind,Region};
use lmrgb_graph::{Graph,Node,Op,Value};
use lmrgb_types::Type;
#[derive(Debug,PartialEq,Eq)]
pub enum Error { Format, Region, Budget, Grammar, Graph(lmrgb_graph::Error) }
/// External descriptor is experimental, not yet serialized or authenticated.
pub fn evaluate(input:&[u8],regions:&[Region],id:u32,count:usize,output:usize,max_bytes:usize,max_nodes:usize)->Result<Value,Error>{
 if count>max_nodes{return Err(Error::Budget)}
 let m=lmrgb_format::decode(input,max_bytes).map_err(|_|Error::Format)?;
 let (w,h)=m.dimensions();
 let d=Directory::new(w,h,regions,1024,max_bytes).map_err(|_|Error::Region)?;
 let r=d.regions().iter().find(|r|r.id==id&&r.kind==Kind::Code).ok_or(Error::Region)?;
 let size=r.w.checked_mul(r.h).ok_or(Error::Budget)?;
 if size>count.saturating_mul(3)||size<count{return Err(Error::Grammar)}
 let mut pixels=Vec::new();pixels.try_reserve_exact(size).map_err(|_|Error::Budget)?;
 for y in 0..r.h {for x in 0..r.w {let i=d.resolve(id,Kind::Code,x,y).map_err(|_|Error::Region)?;let p=m.bytes().get(i..i+3).ok_or(Error::Region)?;pixels.push([p[0],p[1],p[2]]);}}
 let decoded=lmrgb_regional::decode(&pixels,count,max_nodes).map_err(|_|Error::Grammar)?;
 let mut nodes=Vec::new();nodes.try_reserve_exact(count).map_err(|_|Error::Budget)?;
 for n in decoded {let op=match n {lmrgb_grammar::Node::Const(v)=>Op::Const(Value::U24(v)),lmrgb_grammar::Node::Add(a,b)=>Op::Add(a as usize,b as usize),lmrgb_grammar::Node::Mul(a,b)=>Op::Mul(a as usize,b as usize)};nodes.push(Node{ty:Type::U24,op});}
 Graph::validate(&nodes,output,max_nodes).map_err(Error::Graph)?.evaluate(max_nodes).map_err(Error::Graph)
}
#[cfg(test)]mod tests{use super::*;use lmrgb_matrix::Matrix;
fn region()->Region{Region{id:7,kind:Kind::Code,x:1,y:1,w:5,h:1,budget:15}}
fn program()->Vec<u8>{let mut m=Matrix::new(7,3,63).unwrap();for (x,p) in [[1,10,0],[1,20,0],[2,2,1],[1,3,0],[3,2,1]].into_iter().enumerate(){m.set(x+1,1,lmrgb_matrix::Pixel(p[0],p[1],p[2])).unwrap();}lmrgb_format::encode(&m,87).unwrap()}
#[test]fn end_to_end(){assert_eq!(evaluate(&program(),&[region()],7,5,4,63,5),Ok(Value::U24(90)));}
#[test]fn invalid(){let p=program();assert_eq!(evaluate(&p[..86],&[region()],7,5,4,63,5),Err(Error::Format));assert_eq!(evaluate(&p,&[region()],7,5,4,63,4),Err(Error::Budget));assert_eq!(evaluate(&p,&[region()],8,5,4,63,5),Err(Error::Region));assert!(matches!(evaluate(&p,&[region()],7,5,5,63,5),Err(Error::Graph(_))));}
#[test]fn malformed(){let mut p=program();p[24+24]=99;assert_eq!(evaluate(&p,&[region()],7,5,4,63,5),Err(Error::Grammar));}
#[test]fn overlap(){assert_eq!(evaluate(&program(),&[region(),Region{id:8,..region()}],7,5,4,63,5),Err(Error::Region));}
}
