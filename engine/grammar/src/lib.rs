#![forbid(unsafe_code)]
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
pub enum Node { Const(u32), Add(u32,u32), Mul(u32,u32) }
#[derive(Clone,Copy,Debug)]
pub enum Profile { A,B,C }
#[derive(Debug,PartialEq,Eq)]
pub enum Error { Invalid, Range, Budget, Reference }
const MAX: u32 = 0xffffff;
fn word(n:u32)->[u8;3] { [(n>>16) as u8,(n>>8) as u8,n as u8] }
fn value(p:[u8;3])->u32 { ((p[0] as u32)<<16)|((p[1] as u32)<<8)|p[2] as u32 }
fn check(n:Node,i:usize)->Result<(),Error>{ match n { Node::Const(v) if v>MAX=>Err(Error::Range), Node::Add(a,b)|Node::Mul(a,b) if a as usize>=i || b as usize>=i=>Err(Error::Reference), _=>Ok(()) } }
pub fn encode(p:Profile,nodes:&[Node],limit:usize)->Result<Vec<[u8;3]>,Error>{
 let mut out=Vec::new();
 for (i,&n) in nodes.iter().enumerate(){
 check(n,i)?;
 let (op,a,b)=match n {Node::Const(v)=>(1,v,0),Node::Add(a,b)=>(2,a,b),Node::Mul(a,b)=>(3,a,b)};
 if a>MAX || b>MAX {return Err(Error::Range)}
 let (record,len)=match p {
 Profile::A=>{if a>255||b>255{return Err(Error::Range)} ([[op,a as u8,b as u8],[0;3],[0;3]],1)},
 Profile::B=>([[op,0,0],word(a),word(b)],3),
 Profile::C if a<=255&&b<=255=>([[op,a as u8,b as u8],[0;3],[0;3]],1),
 Profile::C=>([[op|128,0,0],word(a),word(b)],3),
 };
 if len>limit.saturating_sub(out.len()){return Err(Error::Budget)}
 out.try_reserve(len).map_err(|_|Error::Budget)?;out.extend_from_slice(&record[..len]);
 } Ok(out)
}
pub fn decode(p:Profile,pixels:&[[u8;3]],limit:usize)->Result<Vec<Node>,Error>{
 let mut out=Vec::new();let mut pos=0;
 while pos<pixels.len(){
 if out.len()>=limit{return Err(Error::Budget)}
 let [tag,g,b]=pixels[pos];pos+=1;
 let wide=matches!(p,Profile::B)||matches!(p,Profile::C)&&tag&128!=0;
 let op=if matches!(p,Profile::C){tag&127}else{tag};
 let (a,b)=if wide {if g!=0||b!=0||pixels.len()-pos<2{return Err(Error::Invalid)} let a=value(pixels[pos]);let b=value(pixels[pos+1]);pos+=2;if matches!(p,Profile::C)&&a<=255&&b<=255{return Err(Error::Invalid)} (a,b)}else{(g as u32,b as u32)};
 let n=match op {1 if b==0=>Node::Const(a),2=>Node::Add(a,b),3=>Node::Mul(a,b),_=>return Err(Error::Invalid)};
 check(n,out.len())?;out.try_reserve(1).map_err(|_|Error::Budget)?;out.push(n);
 }Ok(out)
}
#[cfg(test)] mod tests {use super::*;
 #[test] fn equivalent(){let n=[Node::Const(10),Node::Const(20),Node::Add(0,1),Node::Const(3),Node::Mul(2,3)];for (p,size) in [(Profile::A,5),(Profile::B,15),(Profile::C,5)]{let e=encode(p,&n,15).unwrap();assert_eq!(e.len(),size);assert_eq!(decode(p,&e,5).unwrap(),n);println!("{p:?}: {} pixels / {} bytes",e.len(),e.len()*3);}}
 #[test] fn extension(){let n=[Node::Const(MAX)];assert_eq!(encode(Profile::A,&n,3),Err(Error::Range));for p in [Profile::B,Profile::C]{let e=encode(p,&n,3).unwrap();assert_eq!(decode(p,&e,1).unwrap(),n);assert!(decode(p,&e[..2],1).is_err());}}
 #[test] fn rejects(){assert_eq!(decode(Profile::A,&[[2,0,0]],1),Err(Error::Reference));assert!(decode(Profile::A,&[[1,2,3]],1).is_err());assert!(decode(Profile::C,&[[129,0,0],[0,0,1],[0,0,0]],1).is_err());assert!(decode(Profile::A,&[[99,0,0]],1).is_err());assert_eq!(encode(Profile::A,&[Node::Const(1)],0),Err(Error::Budget));assert_eq!(decode(Profile::A,&[[1,1,0]],0),Err(Error::Budget));}
}
