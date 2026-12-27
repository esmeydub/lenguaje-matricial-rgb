#![forbid(unsafe_code)]
#[derive(Debug,PartialEq,Eq)]
enum Error { Syntax, Budget, Duplicate, Missing, Permission, Type, Cycle }
#[derive(Clone,Copy,Default)]
struct Module { present:bool, exports:[u8;16], deps:u64 }
// 29 module, 30 export (signature 1=U24->U24, 2=()->U24),
// 31 import target+symbol, 32 expected signature, 33 end.
fn validate(p:&[[u8;3]],limit:usize)->Result<usize,Error>{
 if p.len()>4096 || limit>64 {return Err(Error::Budget)}
 let mut m=[Module::default();64]; let mut imports=[[0u16;64];64];
 let mut signatures=[[0u32;64];64]; let mut count=0; let mut i=0;
 while i<p.len(){
  let [op,id,z]=p[i]; let a=id as usize;
  if op!=29||z!=0||a>=64{return Err(Error::Syntax)}
  if m[a].present{return Err(Error::Duplicate)}
  count+=1;if count>limit{return Err(Error::Budget)}
  m[a].present=true;i+=1;
  loop {let &[op,b,c]=p.get(i).ok_or(Error::Syntax)?;i+=1;
   match op {
    30=>{if b>=16||!(1..=2).contains(&c){return Err(Error::Type)} let e=&mut m[a].exports[b as usize];if *e!=0{return Err(Error::Duplicate)} *e=c;},
    31=>{let t=b as usize;let s=c as usize;if t>=64||s>=16{return Err(Error::Syntax)} if t==a{return Err(Error::Cycle)}
     let &[tag,sig,zero]=p.get(i).ok_or(Error::Syntax)?;i+=1;
     if tag!=32||zero!=0||!(1..=2).contains(&sig){return Err(Error::Type)}
     let bit=1u16<<s;if imports[a][t]&bit!=0{return Err(Error::Duplicate)}
     imports[a][t]|=bit;signatures[a][t]|=(sig as u32)<<(2*s);m[a].deps|=1u64<<t;},
    33 if b==0&&c==0=>break,
    _=>return Err(Error::Syntax)
   }
  }
 }
 if count==0{return Err(Error::Syntax)}
 for a in 0..64 {for t in 0..64 {let bits=imports[a][t];if bits==0{continue} if !m[t].present{return Err(Error::Missing)}
 for s in 0..16 {if bits&(1<<s)!=0 {let actual=m[t].exports[s];if actual==0{return Err(Error::Permission)} if actual as u32!=(signatures[a][t]>>(2*s))&3{return Err(Error::Type)}}}}}
 let mut done=0u64;for _ in 0..count {let mut progress=false;for a in 0..64 {let bit=1u64<<a;if m[a].present&&done&bit==0&&m[a].deps&!done==0{done|=bit;progress=true}}if !progress{break}}
 if done.count_ones() as usize!=count{return Err(Error::Cycle)} Ok(count)
}
fn main(){let mut valid=0;let mut rejected=0;
 for a in 0..64u8 {for b in 0..64u8 {if a==b{continue} let p=[[29,a,0],[31,b,0],[32,1,0],[33,0,0],[29,b,0],[30,0,1],[33,0,0]];
 assert_eq!(validate(&p,64),Ok(2));valid+=1;
 for (i,r,e) in [(4,[29,a,0],Error::Duplicate),(5,[30,1,1],Error::Permission),(5,[30,0,2],Error::Type),(1,[31,a,0],Error::Cycle),(2,[32,0,0],Error::Type),(6,[33,1,0],Error::Syntax)] {let mut q=p;q[i]=r;assert_eq!(validate(&q,64),Err(e));rejected+=1;}
 assert_eq!(validate(&p[..4],64),Err(Error::Missing));rejected+=1;
 assert_eq!(validate(&p,1),Err(Error::Budget));rejected+=1;
 let q=[[29,a,0],[30,0,1],[31,b,0],[32,1,0],[33,0,0],[29,b,0],[30,0,1],[31,a,0],[32,1,0],[33,0,0]];
 assert_eq!(validate(&q,64),Err(Error::Cycle));rejected+=1;
 }}
 println!("B016G_MODULES: PASS valid={valid} rejected={rejected}");
}
