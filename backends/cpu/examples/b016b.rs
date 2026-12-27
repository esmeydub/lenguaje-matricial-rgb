#![forbid(unsafe_code)]
mod b016a_semantic;
use b016a_semantic::{Node,Program};
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
enum Type { U24, Bool }
#[derive(Debug,PartialEq,Eq)]
enum Error { Region, Duplicate, Type, Budget, Program }
struct Function { id:u32, x:usize, width:usize, params:Vec<Type>, ret:Type, program:Program }
struct Module { functions:Vec<Function> }
impl Module {
 fn decode(p:&[[u8;3]],limit:usize)->Result<Self,Error>{
  if p.is_empty() || p.len()>limit || limit>65536{return Err(Error::Budget)}
  let mut functions=Vec::<Function>::new(); functions.try_reserve_exact(64).map_err(|_|Error::Budget)?;
  let mut x=0;
  while x<p.len(){
   if functions.len()==64{return Err(Error::Budget)}
   let [tag,a,b]=p[x]; if tag!=8{return Err(Error::Region)}
   let id=u32::from(a)*256+u32::from(b);
   if functions.iter().any(|f|f.id==id){return Err(Error::Duplicate)}
   let &[tag,arity,ret]=p.get(x+1).ok_or(Error::Region)?;
   if tag!=9||arity>2||ret!=1{return Err(Error::Type)}
   let &[tag,hi,lo]=p.get(x+2).ok_or(Error::Region)?;
   if tag!=10{return Err(Error::Region)}
   let n=usize::from(hi)*256+usize::from(lo);
   if n==0||n>256{return Err(Error::Budget)}
   let start=x+3+usize::from(arity); let end=start+n+1;
   let body=p.get(start..end).ok_or(Error::Region)?;
   let mut params=Vec::new(); params.try_reserve_exact(usize::from(arity)).map_err(|_|Error::Budget)?;
   for i in 0..arity {if p.get(x+3+usize::from(i))!=Some(&[11,i,1]){return Err(Error::Type)} params.push(Type::U24);}
   let mut nodes=Vec::new();nodes.try_reserve_exact(n).map_err(|_|Error::Budget)?;
   for &[op,a,b] in &body[..n]{let (a,b)=(usize::from(a),usize::from(b));nodes.push(match op{4 if b==0=>Node::Input(a as u8),1=>Node::Const((a*256+b) as u32),2=>Node::Add(a,b),3=>Node::Mul(a,b),5=>Node::Sub(a,b),6=>Node::Div(a,b),_=>return Err(Error::Program)});}
   let [tag,out,z]=body[n];if tag!=7||z!=0{return Err(Error::Program)}
   let program=Program::new(&nodes,usize::from(out),usize::from(arity)).map_err(|_|Error::Program)?;
   functions.push(Function{id,x,width:end-x,params,ret:Type::U24,program});x=end;
  }
  Ok(Self{functions})
 }
 fn function(&self,id:u32)->Option<&Function>{self.functions.iter().find(|f|f.id==id)}
}
fn sample(id:u8,op:u8)->Vec<[u8;3]>{vec![[8,0,id],[9,2,1],[10,0,3],[11,0,1],[11,1,1],[4,0,0],[4,1,0],[op,0,1],[7,2,0]]}
fn main(){
 assert_ne!(Type::Bool,Type::U24);
 let mut p=sample(1,2);p.extend(sample(2,3));
 let m=Module::decode(&p,65536).unwrap();let f=m.function(1).unwrap();let g=m.function(2).unwrap();
 assert_eq!((f.x,f.width,g.x,g.width),(0,9,9,9));assert_eq!(f.params,[Type::U24,Type::U24]);assert_eq!(f.ret,Type::U24);assert_eq!(f.program.inputs(),2);assert_eq!(f.program.output(),2);assert_eq!(f.program.nodes().len(),3);
 for a in 0..100u32 {for b in 0..100u32 {assert_eq!(f.program.evaluate(&[a,b]).unwrap(),a+b);assert_eq!(g.program.evaluate(&[a,b]).unwrap(),a*b);}}
 assert!(f.program.evaluate(&[0xffffff,1]).is_err());assert!(f.program.evaluate(&[1]).is_err());assert!(m.function(3).is_none());
 let mut bad=0;for i in 0..p.len(){if i==9{continue}assert!(Module::decode(&p[..i],65536).is_err());bad+=1;}
 for (i,v) in [(0,[0,0,1]),(1,[9,2,2]),(2,[10,0,0]),(3,[11,0,2]),(5,[4,1,0]),(7,[2,3,0]),(8,[7,3,0]),(9,[8,0,1])]{let mut q=p.clone();q[i]=v;assert!(Module::decode(&q,65536).is_err());bad+=1;}
 assert!(Module::decode(&p,17).is_err());bad+=1;
 println!("B016B: PASS functions=2 evaluations=20000 structural_reject={bad}");
}
