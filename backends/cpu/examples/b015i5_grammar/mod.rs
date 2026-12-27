use super::b015i2_semantic::{Node,Program};
fn number(p:[u8;3])->usize{((p[0] as usize)<<16)|((p[1] as usize)<<8)|p[2] as usize}
fn take(p:&[[u8;3]],j:&mut usize)->Result<[u8;3],()>{let v=*p.get(*j).ok_or(())?;*j+=1;Ok(v)}
fn reference(p:&[[u8;3]],j:&mut usize,i:usize,x:u8)->Result<usize,()>{let d=if x==0{let d=number(take(p,j)?);if d<=255{return Err(())}d}else{x as usize};i.checked_sub(d).ok_or(())}
pub(super) fn decode(p:&[[u8;3]])->Result<(Vec<Node>,usize,usize),()>{
 if p.len()>3074{return Err(())}let mut j=0;let [tag,inputs,z]=take(p,&mut j)?;if tag!=0||inputs>2||z!=0{return Err(())}
 let mut n=Vec::new();n.try_reserve_exact(p.len().min(1024)).map_err(|_|())?;
 loop{let [op,a,b]=take(p,&mut j)?;let i=n.len();if op==7{if b!=0{return Err(())}let out=reference(p,&mut j,i,a)?;if j!=p.len(){return Err(())}Program::new(&n,out,inputs as usize).map_err(|_|())?;return Ok((n,out,inputs as usize))}if i>=1024{return Err(())}
 let v=match op{4 if b==0=>Node::Input(a),1=>Node::Const(u32::from(a)*256+u32::from(b)),129 if a==0&&b==0=>{let x=number(take(p,&mut j)?);if x<=65535{return Err(())}Node::Const(x as u32)},2|3|5|6=>{let x=reference(p,&mut j,i,a)?;let y=reference(p,&mut j,i,b)?;match op{2=>Node::Add(x,y),3=>Node::Mul(x,y),5=>Node::Sub(x,y),_=>Node::Div(x,y)}},_=>return Err(())};n.push(v);
 }
}
