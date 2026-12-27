#![forbid(unsafe_code)]
mod b016h1_ir;
use b016h1_ir::{Type::*,Op::*,Node,Function};
use std::{fmt::Write,fs};
// Emit GNU assembly from validated IR, never from untrusted text.
fn emit(f:&Function)->Result<String,()> {
 if f.params()!=[U24,U24] {return Err(())}
 let mut s=String::new(); s.try_reserve(200000).map_err(|_|())?;
 let frame=(4*f.nodes().len()+15)&!15;
 writeln!(s,".text\n.globl mrg_fn\n.type mrg_fn,@function\nmrg_fn:\n sub ${frame}, %rsp\n cmp $16777215,%edi\n ja .Lrange\n cmp $16777215,%esi\n ja .Lrange").unwrap();
 let slot=|i:usize|4*i;
 for (i,n) in f.nodes().iter().enumerate(){
  match n.op {
   Input(k)=>writeln!(s," mov %{},%eax",if k==0{"edi"}else{"esi"}).unwrap(),
   Const(v)=>writeln!(s," mov ${v},%eax").unwrap(),
   Select(c,a,b)=>writeln!(s," mov {}(%rsp),%eax\n cmpl $0,{}(%rsp)\n cmove {}(%rsp),%eax",slot(a),slot(c),slot(b)).unwrap(),
   op=>{let (a,b)=match op{Add(a,b)|Sub(a,b)|Mul(a,b)|Div(a,b)|Lt(a,b)|Eq(a,b)=>(a,b),_=>return Err(())};
    writeln!(s," mov {}(%rsp),%eax\n mov {}(%rsp),%ecx",slot(a),slot(b)).unwrap();
    s.push_str(match op {Add(..)=>" add %ecx,%eax\n cmp $16777215,%eax\n ja .Loverflow\n",Sub(..)=>" sub %ecx,%eax\n jb .Loverflow\n",Mul(..)=>" mul %ecx\n test %edx,%edx\n jnz .Loverflow\n cmp $16777215,%eax\n ja .Loverflow\n",Div(..)=>" test %ecx,%ecx\n jz .Lzero\n xor %edx,%edx\n div %ecx\n",Lt(..)=>" cmp %ecx,%eax\n setb %al\n movzbl %al,%eax\n",Eq(..)=>" cmp %ecx,%eax\n sete %al\n movzbl %al,%eax\n",_=>return Err(())});
   }
  }
  writeln!(s," mov %eax,{}(%rsp)",slot(i)).unwrap();
 }
 writeln!(s," mov {}(%rsp),%eax\n xor %edx,%edx\n jmp .Ldone\n.Loverflow:\n xor %eax,%eax\n mov $1,%edx\n jmp .Ldone\n.Lzero:\n xor %eax,%eax\n mov $2,%edx\n jmp .Ldone\n.Lrange:\n xor %eax,%eax\n mov $3,%edx\n.Ldone:\n add ${frame},%rsp\n ret\n.size mrg_fn,.-mrg_fn\n.section .note.GNU-stack,\"\",@progbits",slot(f.output())).unwrap();
 Ok(s)
}
fn main(){
 let n=[Node{ty:U24,op:Input(0)},Node{ty:U24,op:Input(1)},Node{ty:U24,op:Const(1)},Node{ty:U24,op:Add(0,2)},Node{ty:U24,op:Sub(3,2)},Node{ty:U24,op:Mul(4,1)},Node{ty:U24,op:Div(5,1)},Node{ty:Bool,op:Lt(0,1)},Node{ty:Bool,op:Eq(0,1)},Node{ty:U24,op:Select(7,5,6)},Node{ty:U24,op:Select(8,2,9)}];
 let f=Function::new(&[U24,U24],&n,10,U24).unwrap();
 let path=std::env::args_os().nth(1).expect("output");fs::write(path,emit(&f).unwrap()).unwrap();
 println!("B016H4A_EMISSION: PASS nodes={}",f.nodes().len());
}
