#![forbid(unsafe_code)]
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
pub enum Kind { Code, Data, Types, References }
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
pub struct Region { pub id:u32, pub kind:Kind, pub x:usize, pub y:usize, pub w:usize, pub h:usize, pub budget:usize }
#[derive(Debug,PartialEq,Eq)]
pub enum Error { Bounds, Budget, Duplicate, Overlap, Missing, Kind, Allocation }
pub struct Directory { w:usize,h:usize,regions:Vec<Region> }
impl Directory {
 pub fn new(w:usize,h:usize,regions:&[Region],max_regions:usize,max_bytes:usize)->Result<Self,Error>{
  if w==0||h==0{return Err(Error::Bounds)}
  let total=w.checked_mul(h).and_then(|v|v.checked_mul(3)).ok_or(Error::Budget)?;
  if total>max_bytes||regions.len()>max_regions||regions.len()>1024{return Err(Error::Budget)}
  for (i,r) in regions.iter().enumerate(){
   let ex=r.x.checked_add(r.w).ok_or(Error::Bounds)?;let ey=r.y.checked_add(r.h).ok_or(Error::Bounds)?;
   if r.w==0||r.h==0||ex>w||ey>h{return Err(Error::Bounds)}
   let bytes=r.w.checked_mul(r.h).and_then(|v|v.checked_mul(3)).ok_or(Error::Budget)?;
   if bytes>r.budget{return Err(Error::Budget)}
   for q in &regions[..i]{
    if q.id==r.id{return Err(Error::Duplicate)}
    if r.x<q.x+q.w&&q.x<ex&&r.y<q.y+q.h&&q.y<ey{return Err(Error::Overlap)}
   }
  }
  let mut out=Vec::new();out.try_reserve_exact(regions.len()).map_err(|_|Error::Allocation)?;out.extend_from_slice(regions);
  Ok(Self{w,h,regions:out})
 }
 pub fn resolve(&self,id:u32,kind:Kind,x:usize,y:usize)->Result<usize,Error>{
  let r=self.regions.iter().find(|r|r.id==id).ok_or(Error::Missing)?;
  if r.kind!=kind{return Err(Error::Kind)}
  if x>=r.w||y>=r.h{return Err(Error::Bounds)}
  Ok(((r.y+y)*self.w+r.x+x)*3)
 }
 pub fn dimensions(&self)->(usize,usize){(self.w,self.h)}
 pub fn regions(&self)->&[Region]{&self.regions}
}
#[cfg(test)]mod tests{use super::*;
fn r(id:u32,x:usize,y:usize)->Region{Region{id,kind:Kind::Data,x,y,w:2,h:2,budget:12}}
#[test]fn coordinates(){let d=Directory::new(4,4,&[r(1,0,0),r(2,2,2)],2,48).unwrap();assert_eq!(d.resolve(2,Kind::Data,1,1),Ok(45));assert_eq!(d.resolve(1,Kind::Code,0,0),Err(Error::Kind));assert_eq!(d.resolve(3,Kind::Data,0,0),Err(Error::Missing));assert_eq!(d.resolve(1,Kind::Data,2,0),Err(Error::Bounds));}
#[test]fn invalid(){assert!(matches!(Directory::new(4,4,&[r(1,0,0),r(2,1,1)],2,48),Err(Error::Overlap)));assert!(matches!(Directory::new(4,4,&[r(1,0,0),r(1,2,2)],2,48),Err(Error::Duplicate)));assert!(matches!(Directory::new(4,4,&[r(1,usize::MAX,0)],2,48),Err(Error::Bounds)));assert!(matches!(Directory::new(4,4,&[r(1,0,0)],2,47),Err(Error::Budget)));let mut a=r(1,0,0);a.budget=11;assert!(matches!(Directory::new(4,4,&[a],2,48),Err(Error::Budget)));}
#[test]fn adjacent(){assert!(Directory::new(4,4,&[r(1,0,0),r(2,2,0),r(3,0,2),r(4,2,2)],4,48).is_ok());}
}
