use super::ir::{Interface, MAX_FUEL};
use super::memory::{Place, Region};
use super::plan::{Block, Function, Instruction, Slot};
use crate::b016h1_ir::Op;
use std::fmt::{self, Write};

pub(super) fn assembly(functions: &[Function<'_>]) -> String {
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

    fn function(&mut self, function: &Function<'_>) {
        let id = self.id;
        if function.public {
            self.line(format_args!(
                ".globl mrg_c2_{id}\n.type mrg_c2_{id},@function\nmrg_c2_{id}:\n\
                 cmp $16777215,%edi\n ja .L{id}_input\n cmp $16777215,%esi\n ja .L{id}_input\n\
                 cmp ${MAX_FUEL},%edx\n ja .L{id}_input\n\
                 sub $8,%rsp\n mov %edx,(%rsp)\n mov %rsp,%rdx\n xor %ecx,%ecx\n call .L{id}_body\n add $8,%rsp\n ret\n\
                 .L{id}_input:\n xor %eax,%eax\n mov $3,%edx\n ret\n.size mrg_c2_{id},.-mrg_c2_{id}"
            ));
        }
        let frame = function.frame;
        let a = offset(function.body.params[0]);
        let b = offset(function.body.params[1]);
        self.line(format_args!(
            ".L{id}_body:\n sub ${frame},%rsp\n mov %rdx,0(%rsp)\n mov %rcx,8(%rsp)\n mov %edi,{a}(%rsp)\n mov %esi,{b}(%rsp)\n cld"
        ));
        self.block(&function.body);
        let result = offset(function.body.result);
        self.line(format_args!(
            " mov {result}(%rsp),%eax\n xor %edx,%edx\n jmp .L{id}_cleanup\n\
             .L{id}_overflow:\n mov $1,%edx\n jmp .L{id}_error\n\
             .L{id}_zero:\n mov $2,%edx\n jmp .L{id}_error\n\
             .L{id}_fuel:\n mov $4,%edx\n jmp .L{id}_error\n\
             .L{id}_bounds:\n mov $5,%edx\n\
             .L{id}_error:\n xor %eax,%eax\n\
             .L{id}_cleanup:\n mov %eax,%r9d\n xor %eax,%eax"
        ));
        for &region in &function.locals {
            self.fill(region);
        }
        if let Interface::Take(len) = function.interface {
            self.fill(Region {
                place: Place::Imported,
                len,
            });
        }
        self.line(format_args!(" mov %r9d,%eax\n add ${frame},%rsp\n ret"));
    }

    fn tick(&mut self) {
        let id = self.id;
        self.line(format_args!(
            " mov 0(%rsp),%r11\n cmpl $0,(%r11)\n je .L{id}_fuel\n subl $1,(%r11)"
        ));
    }

    fn load(&mut self, source: Slot, register: &str) {
        let source = offset(source);
        self.line(format_args!(" mov {source}(%rsp),{register}"));
    }

    fn store(&mut self, dest: Slot) {
        let dest = offset(dest);
        self.line(format_args!(" mov %eax,{dest}(%rsp)"));
    }

    fn copy(&mut self, source: Slot, dest: Slot) {
        self.load(source, "%eax");
        self.store(dest);
    }

    fn address(&mut self, region: Region, register: &str) {
        match region.place {
            Place::Local(word) => self.line(format_args!(" lea {}(%rsp),{register}", word * 4)),
            Place::Imported => self.line(format_args!(" mov 8(%rsp),{register}")),
        }
    }

    fn fill(&mut self, region: Region) {
        self.address(region, "%rdi");
        self.line(format_args!(" mov ${},%ecx\n rep stosl", region.len));
    }

    fn indexed_address(&mut self, region: Region, index: Slot) {
        let id = self.id;
        self.load(index, "%ecx");
        self.line(format_args!(
            " cmp ${},%ecx\n jae .L{id}_bounds",
            region.len
        ));
        self.address(region, "%rdi");
    }

    fn block(&mut self, block: &Block<'_>) {
        for step in &block.steps {
            self.tick();
            self.step(step);
        }
    }

    fn step(&mut self, step: &Instruction<'_>) {
        let id = self.id;
        match step {
            Instruction::Expr {
                slots,
                body,
                result,
            } => {
                for (node, slot) in body.nodes().iter().zip(slots).skip(body.params().len()) {
                    self.expr(*slot, node.op, slots);
                }
                self.copy(slots[body.output()], *result);
            }
            Instruction::Ownership => {}
            Instruction::Create { region, init } => {
                self.load(*init, "%eax");
                self.fill(*region);
            }
            Instruction::Drop(region) => {
                self.line(format_args!(" xor %eax,%eax"));
                self.fill(*region);
            }
            Instruction::Load {
                region,
                index,
                result,
            } => {
                self.indexed_address(*region, *index);
                self.line(format_args!(" mov (%rdi,%rcx,4),%eax"));
                self.store(*result);
            }
            Instruction::Store {
                region,
                index,
                value,
            } => {
                self.indexed_address(*region, *index);
                self.load(*value, "%eax");
                self.line(format_args!(" mov %eax,(%rdi,%rcx,4)"));
            }
            Instruction::Call {
                target,
                args,
                view,
                result,
            } => {
                self.load(args[0], "%edi");
                self.load(args[1], "%esi");
                self.line(format_args!(" mov 0(%rsp),%rdx"));
                if let Some(region) = view {
                    self.address(*region, "%rcx");
                } else {
                    self.line(format_args!(" xor %ecx,%ecx"));
                }
                self.line(format_args!(
                    " call .L{target}_body\n test %edx,%edx\n jnz .L{id}_error"
                ));
                self.store(*result);
            }
            Instruction::If {
                condition,
                yes,
                no,
                result,
            } => {
                let label = result.word;
                let condition = offset(*condition);
                self.line(format_args!(
                    " cmpl $0,{condition}(%rsp)\n je .L{id}_{label}_else"
                ));
                for (&arg, &param) in yes.args.iter().zip(&yes.body.params) {
                    self.copy(arg, param);
                }
                self.block(&yes.body);
                self.copy(yes.body.result, *result);
                self.line(format_args!(
                    " jmp .L{id}_{label}_join\n.L{id}_{label}_else:"
                ));
                for (&arg, &param) in no.args.iter().zip(&no.body.params) {
                    self.copy(arg, param);
                }
                self.block(&no.body);
                self.copy(no.body.result, *result);
                self.line(format_args!(".L{id}_{label}_join:"));
            }
            Instruction::Repeat {
                count,
                counter,
                initial,
                captures,
                result,
            } => {
                let label = result.word;
                self.copy(*initial, *result);
                let counter = offset(*counter);
                self.line(format_args!(
                    " movl ${count},{counter}(%rsp)\n.L{id}_{label}_loop:\n\
                     cmpl $0,{counter}(%rsp)\n je .L{id}_{label}_exit"
                ));
                self.tick();
                self.copy(*result, captures.body.params[0]);
                for (&arg, &param) in captures.args.iter().zip(&captures.body.params[1..]) {
                    self.copy(arg, param);
                }
                self.block(&captures.body);
                self.copy(captures.body.result, *result);
                self.line(format_args!(
                    " subl $1,{counter}(%rsp)\n jmp .L{id}_{label}_loop\n.L{id}_{label}_exit:"
                ));
            }
        }
    }

    fn expr(&mut self, dest: Slot, op: Op, slots: &[Slot]) {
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

fn offset(slot: Slot) -> usize {
    slot.word * 4
}
