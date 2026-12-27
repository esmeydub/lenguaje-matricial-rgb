#![forbid(unsafe_code)]
mod b016h1_ir;
use b016h1_ir::{Type::*,Op,Op::*,Node,Function};
use std::{fmt::Write,fs};
// Emit GNU assembly from validated IR, never from untrusted text.
fn emit(f:&Function,id:usize)->Result<String,()> {
 if f.params()!=[U24,U24] {return Err(())}
 let mut s=String::new(); s.try_reserve(200000).map_err(|_|())?;
 let frame=(4*f.nodes().len()+15)&!15;
 writeln!(s,".text\n.globl mrg_{id}\n.type mrg_{id},@function\nmrg_{id}:\n sub ${frame}, %rsp\n cmp $16777215,%edi\n ja .Lrange{id}\n cmp $16777215,%esi\n ja .Lrange{id}").unwrap();
 let slot=|i:usize|4*i;
 for (i,n) in f.nodes().iter().enumerate(){
  match n.op {
   Input(k)=>writeln!(s," mov %{},%eax",if k==0{"edi"}else{"esi"}).unwrap(),
   Const(v)=>writeln!(s," mov ${v},%eax").unwrap(),
   Select(c,a,b)=>writeln!(s," mov {}(%rsp),%eax\n cmpl $0,{}(%rsp)\n cmove {}(%rsp),%eax",slot(a),slot(c),slot(b)).unwrap(),
   op=>{let (a,b)=match op{Add(a,b)|Sub(a,b)|Mul(a,b)|Div(a,b)|Lt(a,b)|Eq(a,b)=>(a,b),_=>return Err(())};
    writeln!(s," mov {}(%rsp),%eax\n mov {}(%rsp),%ecx",slot(a),slot(b)).unwrap();
    s.push_str(&match op {Add(..)=>" add %ecx,%eax\n cmp $16777215,%eax\n ja .Loverflow{id}\n",Sub(..)=>" sub %ecx,%eax\n jb .Loverflow{id}\n",Mul(..)=>" mul %ecx\n test %edx,%edx\n jnz .Loverflow{id}\n cmp $16777215,%eax\n ja .Loverflow{id}\n",Div(..)=>" test %ecx,%ecx\n jz .Lzero{id}\n xor %edx,%edx\n div %ecx\n",Lt(..)=>" cmp %ecx,%eax\n setb %al\n movzbl %al,%eax\n",Eq(..)=>" cmp %ecx,%eax\n sete %al\n movzbl %al,%eax\n",_=>return Err(())}.replace("{id}",&id.to_string()));
   }
  }
  writeln!(s," mov %eax,{}(%rsp)",slot(i)).unwrap();
 }
 writeln!(s," mov {}(%rsp),%eax\n xor %edx,%edx\n jmp .Ldone{id}\n.Loverflow{id}:\n xor %eax,%eax\n mov $1,%edx\n jmp .Ldone{id}\n.Lzero{id}:\n xor %eax,%eax\n mov $2,%edx\n jmp .Ldone{id}\n.Lrange{id}:\n xor %eax,%eax\n mov $3,%edx\n.Ldone{id}:\n add ${frame},%rsp\n ret\n.size mrg_{id},.-mrg_{id}\n.section .note.GNU-stack,\"\",@progbits",slot(f.output())).unwrap();
 Ok(s)
}

// Calls are explicit SSA-producing steps in a restricted two-argument chain.
#[derive(Clone,Copy)]
struct Call { target:usize, a:usize,b:usize }
struct Body { module:u8, public:bool, ir:Function, calls:Vec<Call>, output:usize }
fn link(b:&[Body],budget:usize)->Result<String,()> {
 if b.is_empty()||b.len()>64{return Err(())}
 let mut depth=[0usize;64];let mut stack=[0usize;64];let mut s=String::new();
 for (i,f) in b.iter().enumerate(){
  if f.ir.params()!=[U24,U24] || f.ir.nodes()[f.ir.output()].ty!=U24 || f.calls.len()>64 || f.output>=3+f.calls.len(){return Err(())}
  let frame=((3+f.calls.len())*4+15)&!15;let frame=frame+8;
  depth[i]=1;stack[i]=frame+8+((f.ir.nodes().len()*4+15)&!15)+8;
  for (j,c) in f.calls.iter().enumerate(){
   if c.target>=i||c.a>=3+j||c.b>=3+j{return Err(())}
   if b[c.target].module!=f.module&&!b[c.target].public{return Err(())}
   depth[i]=depth[i].max(1+depth[c.target]);stack[i]=stack[i].max(frame+8+stack[c.target]);
  }
  if depth[i]>16||stack[i]>budget{return Err(())}
  s.push_str(&emit(&f.ir,i)?);
  writeln!(s,".text\n.globl chain_{i}\nchain_{i}:\n sub ${frame},%rsp\n mov %edi,0(%rsp)\n mov %esi,4(%rsp)\n call mrg_{i}\n test %edx,%edx\n jnz .Lchain_done{i}\n mov %eax,8(%rsp)").unwrap();
  for (j,c) in f.calls.iter().enumerate(){writeln!(s," mov {}(%rsp),%edi\n mov {}(%rsp),%esi\n call chain_{}\n test %edx,%edx\n jnz .Lchain_done{i}\n mov %eax,{}(%rsp)",4*c.a,4*c.b,c.target,4*(3+j)).unwrap();}
  writeln!(s," mov {}(%rsp),%eax\n xor %edx,%edx\n.Lchain_done{i}:\n add ${frame},%rsp\n ret",4*f.output).unwrap();
 }
 Ok(s)
}
fn body(module:u8,public:bool,op:Op,calls:Vec<Call>,output:usize)->Body{
 let n=[Node{ty:U24,op:Input(0)},Node{ty:U24,op:Input(1)},Node{ty:U24,op}];
 Body{module,public,ir:Function::new(&[U24,U24],&n,2,U24).unwrap(),calls,output}
}
fn main(){
 let mut b=vec![body(1,true,Mul(0,1),vec![],2),body(2,true,Add(0,1),vec![Call{target:0,a:2,b:1},Call{target:0,a:3,b:0}],4)];
 let s=link(&b,65536).unwrap();assert!(link(&b,1).is_err());
 b[0].public=false;assert!(link(&b,65536).is_err());b[0].public=true;
 b[1].calls[0].target=1;assert!(link(&b,65536).is_err());b[1].calls[0].target=0;
 b[1].calls[0].a=3;assert!(link(&b,65536).is_err());
 fs::write(std::env::args_os().nth(1).unwrap(),s).unwrap();println!("B016H4B_LINK: PASS rejected=4");
}
