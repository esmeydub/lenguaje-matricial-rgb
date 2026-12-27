#![forbid(unsafe_code)]
mod b016h1_ir;
use b016h1_ir::{Function,Node,Op,Type};
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
enum Obj { Dead, Owned(u8), Read(u8,u8), Write(u8,u8) }
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
struct State { objects:[Obj;16], loans:[bool;16], used:u16 }
impl State { fn empty()->Self {Self{objects:[Obj::Dead;16],loans:[false;16],used:0}} }
#[derive(Clone,Copy)]
enum Step { Create(usize,u8), Borrow(usize,usize,bool), Access(usize,usize,u8,bool), End(usize,usize), Drop(usize) }
enum Flow<'a> { Steps(&'a [Step]), Branch(usize,&'a [Flow<'a>],&'a [Flow<'a>]), Loop(u16,&'a [Flow<'a>]) }
fn step(s:&mut State,op:Step,budget:u16)->Result<(),()> {
 match op {
 Step::Create(i,n)=>{let o=s.objects.get_mut(i).ok_or(())?;if *o!=Obj::Dead||n==0{return Err(())} s.used=s.used.checked_add(u16::from(n)*3).ok_or(())?;if s.used>budget{return Err(())} *o=Obj::Owned(n);},
 Step::Borrow(i,l,w)=>{let o=s.objects.get_mut(i).ok_or(())?;let loan=s.loans.get_mut(l).ok_or(())?;if *loan{return Err(())} let Obj::Owned(n)=*o else{return Err(())};*o=if w{Obj::Write(n,l as u8)}else{Obj::Read(n,l as u8)};*loan=true;},
 Step::Access(i,l,k,w)=>{let o=*s.objects.get(i).ok_or(())?;match o {Obj::Read(n,id) if !w&&usize::from(id)==l&&k<n=>{},Obj::Write(n,id) if usize::from(id)==l&&k<n=>{},_=>return Err(())}},
 Step::End(i,l)=>{let o=s.objects.get_mut(i).ok_or(())?;let n=match *o{Obj::Read(n,id)|Obj::Write(n,id) if usize::from(id)==l=>n,_=>return Err(())};*s.loans.get_mut(l).ok_or(())?=false;*o=Obj::Owned(n);},
 Step::Drop(i)=>{let o=s.objects.get_mut(i).ok_or(())?;let Obj::Owned(n)=*o else{return Err(())};s.used-=u16::from(n)*3;*o=Obj::Dead;}
 } Ok(())
}
fn walk(ir:&Function,flow:&[Flow<'_>],mut s:State,budget:u16,depth:u8,fuel:&mut usize)->Result<State,()> {
 if depth>16{return Err(())}
 for f in flow { *fuel=fuel.checked_sub(1).ok_or(())?;match f {
 Flow::Steps(ops)=>{for &op in *ops{*fuel=fuel.checked_sub(1).ok_or(())?;step(&mut s,op,budget)?;}},
 Flow::Branch(c,a,b)=>{if ir.nodes().get(*c).map(|n|n.ty)!=Some(Type::Bool){return Err(())}let x=walk(ir,a,s,budget,depth+1,fuel)?;let y=walk(ir,b,s,budget,depth+1,fuel)?;if x!=y{return Err(())}s=x;},
 Flow::Loop(n,body)=>{if *n>4096{return Err(())}if walk(ir,body,s,budget,depth+1,fuel)?!=s{return Err(())}}
 }} Ok(s)
}
fn validate(ir:&Function,f:&[Flow<'_>],budget:u16)->Result<(),()> {let mut fuel=4096;if walk(ir,f,State::empty(),budget,0,&mut fuel)?!=State::empty(){return Err(())}Ok(())}
fn main(){let ir=Function::new(&[Type::U24,Type::U24],&[Node{ty:Type::U24,op:Op::Input(0)},Node{ty:Type::U24,op:Op::Input(1)},Node{ty:Type::Bool,op:Op::Lt(0,1)}],2,Type::Bool).unwrap();assert_eq!(ir.params().len(),2);assert_eq!(ir.output(),2);
 let(mut valid,mut rejected)=(0,0);
 for n in 1..=255u8 {let start=[Step::Create(0,n)];let end=[Step::Drop(0)];let read=[Step::Borrow(0,0,false),Step::Access(0,0,n-1,false),Step::End(0,0)];let write=[Step::Borrow(0,1,true),Step::Access(0,1,n-1,true),Step::End(0,1)];let a=[Flow::Steps(&read)];let b=[Flow::Steps(&write)];let budget=u16::from(n)*3;
 let good=[Flow::Steps(&start),Flow::Branch(2,&a,&b),Flow::Loop(4096,&b),Flow::Steps(&end)];assert_eq!(validate(&ir,&good,budget),Ok(()));valid+=1;
 let bad=[Step::Borrow(0,0,false)];let leak=[Flow::Steps(&bad)];let oob=[Step::Borrow(0,0,true),Step::Access(0,0,n,true)];let denied=[Step::Borrow(0,0,false),Step::Access(0,0,0,true)];let stale=[Step::Access(0,0,0,false)];let drop=[Flow::Steps(&end)];
 for f in [vec![Flow::Steps(&start),Flow::Branch(0,&a,&b)],vec![Flow::Steps(&start),Flow::Branch(2,&a,&leak)],vec![Flow::Steps(&start),Flow::Loop(1,&leak)],vec![Flow::Steps(&start),Flow::Loop(4097,&b)],vec![Flow::Steps(&start),Flow::Steps(&oob)],vec![Flow::Steps(&start),Flow::Steps(&denied)],vec![Flow::Steps(&start),Flow::Steps(&stale)],vec![Flow::Steps(&start),Flow::Branch(2,&a,&drop)],vec![Flow::Steps(&start)]] {assert!(validate(&ir,&f,budget).is_err());rejected+=1;}
 assert!(validate(&ir,&good,budget-1).is_err());rejected+=1;
 }assert_eq!((valid,rejected),(255,2550));println!("B016H3_FLOW: PASS valid={valid} rejected={rejected}");}
