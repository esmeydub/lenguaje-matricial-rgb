#![forbid(unsafe_code)]
// Fixed-size static ownership checker. No native execution in this profile.
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
enum Error { Syntax, Lifetime, Permission, Bounds, Budget }
#[derive(Clone,Copy,Default)]
struct Object { live:bool, size:u8, readers:u16, writer:bool }
#[derive(Clone,Copy,Default)]
struct Loan { live:bool, object:usize, write:bool }
fn validate(p:&[[u8;3]],budget:usize)->Result<usize,Error>{
 if p.len()>4096 {return Err(Error::Budget)}
 let mut objects=[Object::default();256]; let mut loans=[Loan::default();256];
 let (mut next,mut nl,mut used,mut peak)=(0usize,0usize,0usize,0usize);
 for &[op,a,b] in p { let (a,b)=(a as usize,b as usize);
 match op {
 21=>{if a!=next || b==0 {return Err(Error::Syntax)}; used=used.checked_add(b*3).ok_or(Error::Budget)?; if used>budget{return Err(Error::Budget)}; peak=peak.max(used); objects[a]=Object{live:true,size:b as u8,..Object::default()}; next+=1;},
 22|23=>{if b!=nl{return Err(Error::Syntax)}; let o=&mut objects[a]; if !o.live{return Err(Error::Lifetime)}; if o.writer || (op==23 && o.readers!=0){return Err(Error::Permission)}; if op==23{o.writer=true}else{o.readers+=1}; loans[b]=Loan{live:true,object:a,write:op==23}; nl+=1;},
 24|25=>{let l=loans[a]; if !l.live{return Err(Error::Lifetime)}; if op==25 && !l.write{return Err(Error::Permission)}; if b>=objects[l.object].size as usize{return Err(Error::Bounds)};},
 26=>{if b!=0{return Err(Error::Syntax)}; let l=&mut loans[a]; if !l.live{return Err(Error::Lifetime)}; let o=&mut objects[l.object]; if l.write{o.writer=false}else{o.readers-=1}; l.live=false;},
 27|28=>{let o=objects[a]; if !o.live{return Err(Error::Lifetime)}; if o.writer||o.readers!=0{return Err(Error::Permission)}; if op==27{if b!=next{return Err(Error::Syntax)}; objects[b]=o; next+=1;}else{if b!=0{return Err(Error::Syntax)}; used-=o.size as usize*3;}; objects[a].live=false;},
 _=>return Err(Error::Syntax)
 }}
 if used!=0 || loans.iter().any(|l|l.live){return Err(Error::Lifetime)}; Ok(peak)
}
fn main(){
 let mut valid=0; let mut rejected=0;
 for size in 1..=255u8 {
 let p=[[21,0,size],[22,0,0],[22,0,1],[24,0,size-1],[24,1,0],[26,0,0],[26,1,0],[23,0,2],[25,2,size-1],[26,2,0],[27,0,1],[28,1,0],[21,2,size],[28,2,0]];
 assert_eq!(validate(&p,size as usize*3),Ok(size as usize*3)); valid+=1;
 for (i,r,e) in [(2,[23,0,1],Error::Permission),(3,[25,0,0],Error::Permission),(3,[24,0,size],Error::Bounds),(5,[28,0,0],Error::Permission),(6,[26,0,0],Error::Lifetime),(11,[28,0,0],Error::Lifetime),(12,[21,0,size],Error::Syntax)] {let mut q=p;q[i]=r;assert_eq!(validate(&q,765),Err(e));rejected+=1;}
 assert_eq!(validate(&p,size as usize*3-1),Err(Error::Budget));rejected+=1;
 assert_eq!(validate(&p[..13],765),Err(Error::Lifetime));rejected+=1;
 }
 println!("B016F_OWNERSHIP: PASS valid={valid} rejected={rejected}");
}
