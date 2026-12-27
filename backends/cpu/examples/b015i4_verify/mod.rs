pub fn verify(b:&[u8])->Result<(),()> {
 if !(176..=16384).contains(&b.len()){return Err(())}
 let mut h=[0u8;176];
 for (i,v,n) in [(0,0x00010102464c457fu64,8),(16,2,2),(18,62,2),(20,1,4),(24,0x4000b0,8),(32,64,8),(52,64,2),(54,56,2),(56,2,2),(64,1,4),(68,5,4),(80,0x400000,8),(88,0x400000,8),(96,b.len() as u64,8),(104,b.len() as u64,8),(112,4096,8),(120,0x6474e551,4),(124,6,4),(168,16,8)] {h[i..i+n].copy_from_slice(&v.to_le_bytes()[..n]);}
 if b[..176]!=h{return Err(())}
 let mut p=P{b:&b[176..],i:0,branches:Vec::new(),frame:0,init:[false;258]};
 p.take(&[0x48,0x81,0xec])?;p.frame=p.word()? as usize;if p.frame<16||p.frame>1024||p.frame%16!=0{return Err(())}
 p.take(&[0x48,0x89,0xe6,0xba,6,0,0,0])?;let read=p.i;
 p.take(&[0x31,0xc0,0x31,0xff,0x0f,5,0x48,0x83,0xf8,0xfc])?;p.branch(0x84,3)?;p.take(&[0x48,0x85,0xc0])?;p.branch(0x8e,1)?;p.take(&[0x48,1,0xc6,0x48,0x29,0xc2])?;p.branch(0x85,3)?;
 p.take(&[0x8b,4,0x24,0x25,255,255,255,0])?;p.slot(0)?;p.take(&[0x0f,0xb7,0x44,0x24,3,0x0f,0xb6,0x54,0x24,5,0xc1,0xe2,16,0x09,0xd0])?;p.slot(0)?;
 let mut nodes=2;
 loop {if p.starts(&[0xb8]){p.take(&[0xb8])?;if p.word()?>65535{return Err(())}}else{p.slot(1)?;if p.starts(&[0x89,4,0x24]){break}p.slot(2)?;
 if p.starts(&[1,0xc8]){p.take(&[1,0xc8])?}else if p.starts(&[0x48,0x0f,0xaf,0xc1]){p.take(&[0x48,0x0f,0xaf,0xc1])?}else if p.starts(&[0x29,0xc8]){p.take(&[0x29,0xc8])?;p.branch(0x82,2)?}else{p.take(&[0x85,0xc9])?;p.branch(0x84,2)?;p.take(&[0x31,0xd2,0xf7,0xf1])?}p.take(&[0x48,0x3d,255,255,255,0])?;p.branch(0x87,2)?;}
 p.slot(0)?;nodes+=1;if nodes>256{return Err(())}}
 p.take(&[0x89,4,0x24,0x48,0x89,0xe6,0xba,3,0,0,0])?;let write=p.i;
 p.take(&[0xb8,1,0,0,0,0xbf,1,0,0,0,0x0f,5,0x48,0x83,0xf8,0xfc])?;p.branch(0x84,4)?;p.take(&[0x48,0x85,0xc0])?;p.branch(0x8e,1)?;p.take(&[0x48,1,0xc6,0x48,0x29,0xc2])?;p.branch(0x85,4)?;
 p.take(&[0x31,0xff,0xb8,60,0,0,0,0x0f,5])?;let io=p.i;p.take(&[0xbf,1,0,0,0,0xb8,60,0,0,0,0x0f,5])?;let ar=p.i;p.take(&[0xbf,2,0,0,0,0xb8,60,0,0,0,0x0f,5])?;
 if p.i!=p.b.len(){return Err(())}for (dest,t) in p.branches{if dest!=[0,io,ar,read,write][t]{return Err(())}}Ok(())
}
struct P<'a>{b:&'a[u8],i:usize,branches:Vec<(usize,usize)>,frame:usize,init:[bool;258]}
impl P<'_>{fn starts(&self,s:&[u8])->bool{self.b[self.i..].starts_with(s)}fn take(&mut self,s:&[u8])->Result<(),()>{if !self.starts(s){return Err(())}self.i+=s.len();Ok(())}fn word(&mut self)->Result<u32,()>{let v=u32::from_le_bytes(self.b.get(self.i..self.i+4).ok_or(())?.try_into().map_err(|_|())?);self.i+=4;Ok(v)}fn branch(&mut self,op:u8,t:usize)->Result<(),()>{self.take(&[15,op])?;let d=self.word()? as i32;let dest=usize::try_from(self.i as i64+d as i64).map_err(|_|())?;self.branches.push((dest,t));Ok(())}fn slot(&mut self,mode:usize)->Result<(),()>{let (op,reg,stack)=match mode{0=>(0x89,0xc0,0x84),1=>(0x8b,0xc0,0x84),_=>(0x8b,0xc8,0x8c)};let k=if self.starts(&[0x41,op]){self.take(&[0x41,op])?;let x=*self.b.get(self.i).ok_or(())?;if x<reg||x>=reg+6{return Err(())}self.i+=1;(x-reg) as usize}else{self.take(&[op,stack,0x24])?;let d=self.word()? as usize;if d<16||d%4!=0||d+4>self.frame{return Err(())}6+(d-16)/4};if mode==0{self.init[k]=true}else if !self.init[k]{return Err(())}Ok(())}}
