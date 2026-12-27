#![forbid(unsafe_code)]
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Error { Empty, Overflow, Budget, Length, Bounds, Allocation }
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Pixel(pub u8, pub u8, pub u8);
pub struct Matrix { width: usize, height: usize, bytes: Vec<u8> }
impl Matrix {
    fn size(w: usize, h: usize, budget: usize) -> Result<usize, Error> {
        if w == 0 || h == 0 { return Err(Error::Empty); }
        let n = w.checked_mul(h).and_then(|n| n.checked_mul(3)).ok_or(Error::Overflow)?;
        if n > budget || n > isize::MAX as usize { return Err(Error::Budget); }
        Ok(n)
    }
    pub fn new(w: usize, h: usize, budget: usize) -> Result<Self, Error> {
        let n = Self::size(w,h,budget)?;
        let mut bytes = Vec::new();
        bytes.try_reserve_exact(n).map_err(|_| Error::Allocation)?;
        bytes.resize(n,0);
        Ok(Self { width:w,height:h,bytes })
    }
    pub fn from_bytes(w:usize,h:usize,bytes:Vec<u8>,budget:usize)->Result<Self,Error>{
        if Self::size(w,h,budget)? != bytes.len(){return Err(Error::Length);}
        if bytes.capacity()>budget{return Err(Error::Budget);}
        Ok(Self{width:w,height:h,bytes})
    }
    pub fn dimensions(&self)->(usize,usize){(self.width,self.height)}
    pub fn bytes(&self)->&[u8]{&self.bytes}
    pub fn into_bytes(self)->Vec<u8>{self.bytes}
    fn offset(&self,x:usize,y:usize)->Result<usize,Error>{
        if x>=self.width || y>=self.height{return Err(Error::Bounds);}
        Ok((y*self.width+x)*3)
    }
    pub fn get(&self,x:usize,y:usize)->Result<Pixel,Error>{
        let i=self.offset(x,y)?; Ok(Pixel(self.bytes[i],self.bytes[i+1],self.bytes[i+2]))
    }
    pub fn set(&mut self,x:usize,y:usize,p:Pixel)->Result<(),Error>{
        let i=self.offset(x,y)?; self.bytes[i..i+3].copy_from_slice(&[p.0,p.1,p.2]); Ok(())
    }
    pub fn pixels(&self)->impl ExactSizeIterator<Item=Pixel> + '_ {
        self.bytes.chunks_exact(3).map(|p|Pixel(p[0],p[1],p[2]))
    }
}
