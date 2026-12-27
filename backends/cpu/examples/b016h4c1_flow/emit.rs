use super::plan::{PlanBlock, PlanFunction, PlanStep, Value};
use crate::b016h1_ir::Op;
use std::fmt::{self, Write};

const MAX_FUEL: u32 = 1_000_000;

pub(super) fn assembly(functions: &[PlanFunction<'_>]) -> String {
    let mut emitter = Emitter {
        text: String::from(".text\n"),
        id: 0,
    };
    for (id, function) in functions.iter().enumerate() {
        emitter.id = id;
        emitter.function(function);
    }
    emitter.line(format_args!(".section .note.GNU-stack,\"\",@progbits"));
    emitter.text
}

struct Emitter {
    text: String,
    id: usize,
}

impl Emitter {
    fn line(&mut self, line: fmt::Arguments<'_>) {
        self.text.write_fmt(line).unwrap();
        self.text.push('\n');
    }

    fn function(&mut self, function: &PlanFunction<'_>) {
        let id = self.id;
        if function.public {
            self.line(format_args!(
                ".globl mrg_c1_{id}\n.type mrg_c1_{id},@function\nmrg_c1_{id}:\n\
                 cmp $16777215,%edi\n ja .L{id}_input\n cmp $16777215,%esi\n ja .L{id}_input\n\
                 cmp ${MAX_FUEL},%edx\n ja .L{id}_input\n\
                 sub $8,%rsp\n mov %edx,(%rsp)\n mov %rsp,%rdx\n call .L{id}_body\n add $8,%rsp\n ret\n\
                 .L{id}_input:\n xor %eax,%eax\n mov $3,%edx\n ret\n.size mrg_c1_{id},.-mrg_c1_{id}"
            ));
        }
        let frame = function.frame;
        let a = offset(function.body.params[0]);
        let b = offset(function.body.params[1]);
        self.line(format_args!(
            ".L{id}_body:\n sub ${frame},%rsp\n mov %rdx,0(%rsp)\n mov %edi,{a}(%rsp)\n mov %esi,{b}(%rsp)"
        ));
        self.block(&function.body);
        let result = offset(function.body.result);
        self.line(format_args!(
            " mov {result}(%rsp),%eax\n xor %edx,%edx\n jmp .L{id}_done\n\
             .L{id}_overflow:\n mov $1,%edx\n jmp .L{id}_error\n\
             .L{id}_zero:\n mov $2,%edx\n jmp .L{id}_error\n\
             .L{id}_fuel:\n mov $4,%edx\n\
             .L{id}_error:\n xor %eax,%eax\n\
             .L{id}_done:\n add ${frame},%rsp\n ret"
        ));
    }

    fn tick(&mut self) {
        let id = self.id;
        self.line(format_args!(
            " mov 0(%rsp),%r11\n cmpl $0,(%r11)\n je .L{id}_fuel\n subl $1,(%r11)"
        ));
    }

    fn copy(&mut self, source: Value, dest: Value) {
        let source = offset(source);
        self.store(dest, format_args!("mov {source}(%rsp),%eax"));
    }

    fn store(&mut self, dest: Value, load: fmt::Arguments<'_>) {
        let dest = offset(dest);
        self.line(format_args!(" {load}\n mov %eax,{dest}(%rsp)"));
    }

    fn block(&mut self, block: &PlanBlock<'_>) {
        for (dest, step) in &block.steps {
            self.tick();
            self.step(*dest, step);
        }
    }

    fn step(&mut self, dest: Value, step: &PlanStep<'_>) {
        let id = self.id;
        let label = dest.slot;
        match step {
            PlanStep::Expr { slots, body } => {
                for (node, slot) in body.nodes().iter().zip(slots).skip(body.params().len()) {
                    self.expr(*slot, node.op, slots);
                }
                self.copy(slots[body.output()], dest);
            }
            PlanStep::Call { target, args } => {
                let a = offset(args[0]);
                let b = offset(args[1]);
                let out = offset(dest);
                self.line(format_args!(
                    " mov {a}(%rsp),%edi\n mov {b}(%rsp),%esi\n mov 0(%rsp),%rdx\n call .L{target}_body\n\
                     test %edx,%edx\n jnz .L{id}_error\n mov %eax,{out}(%rsp)"
                ));
            }
            PlanStep::If { condition, yes, no } => {
                let condition = offset(*condition);
                self.line(format_args!(
                    " cmpl $0,{condition}(%rsp)\n je .L{id}_{label}_else"
                ));
                for (&arg, &param) in yes.args.iter().zip(&yes.body.params) {
                    self.copy(arg, param);
                }
                self.block(&yes.body);
                self.copy(yes.body.result, dest);
                self.line(format_args!(
                    " jmp .L{id}_{label}_join\n.L{id}_{label}_else:"
                ));
                for (&arg, &param) in no.args.iter().zip(&no.body.params) {
                    self.copy(arg, param);
                }
                self.block(&no.body);
                self.copy(no.body.result, dest);
                self.line(format_args!(".L{id}_{label}_join:"));
            }
            PlanStep::Repeat {
                count,
                counter,
                initial,
                captures,
            } => {
                self.copy(*initial, dest);
                let counter = offset(*counter);
                self.line(format_args!(
                    " movl ${count},{counter}(%rsp)\n.L{id}_{label}_loop:\n\
                     cmpl $0,{counter}(%rsp)\n je .L{id}_{label}_exit"
                ));
                self.tick();
                self.copy(dest, captures.body.params[0]);
                for (&arg, &param) in captures.args.iter().zip(&captures.body.params[1..]) {
                    self.copy(arg, param);
                }
                self.block(&captures.body);
                self.copy(captures.body.result, dest);
                self.line(format_args!(
                    " subl $1,{counter}(%rsp)\n jmp .L{id}_{label}_loop\n.L{id}_{label}_exit:"
                ));
            }
        }
    }

    fn expr(&mut self, dest: Value, op: Op, slots: &[Value]) {
        let id = self.id;
        let slot = |i: usize| offset(slots[i]);
        let out = offset(dest);
        use Op::*;
        match op {
            Input(_) => unreachable!("H1 inputs are mapped to existing slots"),
            Const(v) => self.line(format_args!(" movl ${v},{out}(%rsp)")),
            Select(c, a, b) => {
                let (c, a, b) = (slot(c), slot(a), slot(b));
                self.line(format_args!(
                    " mov {a}(%rsp),%eax\n cmpl $0,{c}(%rsp)\n cmove {b}(%rsp),%eax\n mov %eax,{out}(%rsp)"
                ));
            }
            Add(a, b) | Sub(a, b) | Mul(a, b) | Div(a, b) | Lt(a, b) | Eq(a, b) => {
                let (a, b) = (slot(a), slot(b));
                self.line(format_args!(" mov {a}(%rsp),%eax\n mov {b}(%rsp),%ecx"));
                match op {
                    Add(..) => self.line(format_args!(" add %ecx,%eax\n cmp $16777215,%eax\n ja .L{id}_overflow")),
                    Sub(..) => self.line(format_args!(" sub %ecx,%eax\n jb .L{id}_overflow")),
                    Mul(..) => self.line(format_args!(" mul %ecx\n test %edx,%edx\n jnz .L{id}_overflow\n cmp $16777215,%eax\n ja .L{id}_overflow")),
                    Div(..) => self.line(format_args!(" test %ecx,%ecx\n jz .L{id}_zero\n xor %edx,%edx\n div %ecx")),
                    Lt(..) => self.line(format_args!(" cmp %ecx,%eax\n setb %al\n movzbl %al,%eax")),
                    Eq(..) => self.line(format_args!(" cmp %ecx,%eax\n sete %al\n movzbl %al,%eax")),
                    _ => unreachable!(),
                }
                self.line(format_args!(" mov %eax,{out}(%rsp)"));
            }
        }
    }
}

fn offset(value: Value) -> usize {
    value.slot * 4
}
