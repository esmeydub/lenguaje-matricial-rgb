#![forbid(unsafe_code)]
mod b015i2_semantic;
use b015i2_semantic::{Node,Program};
fn word(x:usize)->[u8;3]{[(x>>16) as u8,(x>>8) as u8,x as u8]}
fn number(p:[u8;3])->usize{((p[0] as usize)<<16)|((p[1] as usize)<<8)|p[2] as usize}
fn encode(n:&[Node],out:usize,inputs:usize)->Result<Vec<[u8;3]>,()> {
 Program::new(n,out,inputs).map_err(|_|())?;
 let mut p=Vec::new();p.try_reserve_exact(3*n.len()+2).map_err(|_|())?;
 p.push([0,inputs as u8,0]);
 for (i,&v) in n.iter().enumerate(){
 let (op,a,b)=match v{Node::Input(k)=>{p.push([4,k,0]);continue},Node::Const(x)=>{if x<=65535{p.push([1,(x>>8) as u8,x as u8]);}else{p.push([129,0,0]);p.push(word(x as usize));}continue},Node::Add(a,b)=>(2,a,b),Node::Mul(a,b)=>(3,a,b),Node::Sub(a,b)=>(5,a,b),Node::Div(a,b)=>(6,a,b)};
 let (a,b)=(i-a,i-b);p.push([op,if a<=255{a as u8}else{0},if b<=255{b as u8}else{0}]);if a>255{p.push(word(a));}if b>255{p.push(word(b));}
 }
 let d=n.len()-out;if d<=255{p.push([7,d as u8,0]);}else{p.push([7,0,0]);p.push(word(d));}Ok(p)
}
fn take(p:&[[u8;3]],j:&mut usize)->Result<[u8;3],()>{let v=*p.get(*j).ok_or(())?;*j+=1;Ok(v)}
fn reference(p:&[[u8;3]],j:&mut usize,i:usize,x:u8)->Result<usize,()>{let d=if x==0{let d=number(take(p,j)?);if d<=255{return Err(())}d}else{x as usize};i.checked_sub(d).ok_or(())}
fn decode(p:&[[u8;3]])->Result<(Vec<Node>,usize,usize),()>{
 if p.len()>3074{return Err(())}let mut j=0;let [tag,inputs,z]=take(p,&mut j)?;if tag!=0||inputs>2||z!=0{return Err(())}
 let mut n=Vec::new();n.try_reserve_exact(p.len().min(1024)).map_err(|_|())?;
 loop{let [op,a,b]=take(p,&mut j)?;let i=n.len();if op==7{if b!=0{return Err(())}let out=reference(p,&mut j,i,a)?;if j!=p.len(){return Err(())}Program::new(&n,out,inputs as usize).map_err(|_|())?;return Ok((n,out,inputs as usize))}if i>=1024{return Err(())}
 let v=match op{4 if b==0=>Node::Input(a),1=>Node::Const(u32::from(a)*256+u32::from(b)),129 if a==0&&b==0=>{let x=number(take(p,&mut j)?);if x<=65535{return Err(())}Node::Const(x as u32)},2|3|5|6=>{let x=reference(p,&mut j,i,a)?;let y=reference(p,&mut j,i,b)?;match op{2=>Node::Add(x,y),3=>Node::Mul(x,y),5=>Node::Sub(x,y),_=>Node::Div(x,y)}},_=>return Err(())};n.push(v);
 }
}
fn main(){
 let mut seed=12345u32;let mut next=||{seed=seed.wrapping_mul(1664525).wrapping_add(1013904223);seed};let(mut bytes,mut nodes,mut valid,mut rejected)=(0usize,0usize,0usize,0usize);
 for k in 0..10000 {let inputs=if k%2==0{0}else{2};let mut n=if inputs==2{vec![Node::Input(0),Node::Input(1)]}else{vec![Node::Const(1)]};let len=if k%100==0{1024}else{3+(next()%60) as usize};while n.len()<len{let i=n.len();let a=next() as usize%i;let b=next() as usize%i;n.push(match next()%5{0=>Node::Const(next()&0xffffff),1=>Node::Add(a,b),2=>Node::Mul(a,b),3=>Node::Sub(a,b),_=>Node::Div(a,b)});}let out=next() as usize%n.len();let p=encode(&n,out,inputs).unwrap();let (m,o,t)=decode(&p).unwrap();assert_eq!((&m,o,t),(&n,out,inputs));assert_eq!(encode(&m,o,t).unwrap(),p);let args=[next()&0xffffff,next()&0xffffff];let a=Program::new(&n,out,inputs).unwrap().evaluate(&args[..inputs]);let b=Program::new(&m,o,t).unwrap().evaluate(&args[..inputs]);assert_eq!(a,b);if a.is_ok(){valid+=1}else{rejected+=1}assert!(decode(&p[..p.len()-1]).is_err());let mut extra=p.clone();extra.push([0,0,0]);assert!(decode(&extra).is_err());let mut bad=p.clone();bad[0][2]=1;assert!(decode(&bad).is_err());bytes+=p.len()*3;nodes+=n.len();}
 assert!(decode(&[[0,0,0],[129,0,0],[0,0,1],[7,1,0]]).is_err());assert!(decode(&[[0,0,0],[1,0,1],[7,0,0],[0,0,1]]).is_err());
 let mut n=vec![Node::Const(1);256];n.push(Node::Add(0,255));let p=encode(&n,0,0).unwrap();assert_eq!(decode(&p).unwrap(),(n,0,0));
 println!("B015I3B: PASS programs=10000 valid={valid} arithmetic_reject={rejected} structural_reject=30002 nodes={nodes} rgb_bytes={bytes}");
}
