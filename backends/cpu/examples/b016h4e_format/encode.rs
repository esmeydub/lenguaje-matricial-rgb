use crate::b016h1_ir::{Op, Type};
use crate::b016h4d_flow::{Arm, Block, Function, Handle, Interface, Memory, Mode, Step, Transfer};

use super::{crc32, Error, HEADER, MAGIC, MAX_FUNCTIONS, MAX_WIDTH};

/// Fixture authoring for the integrated profile. The decoder is authoritative.
pub fn encode(functions: &[Function], entry: usize) -> Result<Vec<u8>, Error> {
    if functions.is_empty() || functions.len() > MAX_FUNCTIONS || entry >= functions.len() {
        return Err(Error::Limit);
    }
    let rows: Vec<_> = functions.iter().map(function).collect();
    let width = rows.iter().map(Vec::len).max().ok_or(Error::Limit)? + 1;
    if width > MAX_WIDTH || rows.iter().flatten().any(|&word| word > 0xffffff) {
        return Err(Error::Limit);
    }
    let mut out = Vec::with_capacity(HEADER + width * functions.len() * 3 + 4);
    out.extend(MAGIC);
    for value in [width, functions.len(), entry, 0] {
        out.extend((value as u16).to_le_bytes());
    }
    for row in rows {
        let end = out.len() + width * 3;
        for value in [row.len()].into_iter().chain(row) {
            out.extend_from_slice(&(value as u32).to_be_bytes()[1..]);
        }
        out.resize(end, 0);
    }
    out.extend(crc32(&out).to_le_bytes());
    Ok(out)
}

fn ty(value: Type) -> usize {
    usize::from(value == Type::Bool)
}

fn handle(value: Handle) -> usize {
    (usize::from(value.0) << 16) | usize::from(value.1)
}

fn function(f: &Function) -> Vec<usize> {
    let (tag, len) = match f.memory {
        Interface::Scalar => (0, 0),
        Interface::Loan(Mode::Read, len) => (1, len),
        Interface::Loan(Mode::Write, len) => (2, len),
        Interface::Take(len) => (3, len),
    };
    let mut row = vec![f.module.into(), usize::from(f.public), tag, len.into()];
    block(&f.body, &mut row);
    row
}

fn arm(a: &Arm, row: &mut Vec<usize>) {
    row.push(a.args.len());
    row.extend(&a.args);
    block(&a.body, row);
}

fn block(b: &Block, row: &mut Vec<usize>) {
    row.push(b.params.len());
    row.extend(b.params.iter().copied().map(ty));
    row.extend([b.output, b.steps.len()]);
    for step in &b.steps {
        match step {
            Step::Expr { args, body } => {
                row.extend([0, args.len()]);
                row.extend(args);
                row.push(body.params().len());
                row.extend(body.params().iter().copied().map(ty));
                row.extend([body.output(), body.nodes().len()]);
                for n in body.nodes() {
                    row.push(ty(n.ty));
                    match n.op {
                        Op::Input(a) => row.extend([0, a.into()]),
                        Op::Const(a) => row.extend([1, a as usize]),
                        Op::Add(a, b) => row.extend([2, a, b]),
                        Op::Sub(a, b) => row.extend([3, a, b]),
                        Op::Mul(a, b) => row.extend([4, a, b]),
                        Op::Div(a, b) => row.extend([5, a, b]),
                        Op::Lt(a, b) => row.extend([6, a, b]),
                        Op::Eq(a, b) => row.extend([7, a, b]),
                        Op::Select(a, b, c) => row.extend([8, a, b, c]),
                    }
                }
            }
            Step::Call {
                target,
                args: [a, b],
                transfer,
            } => {
                row.extend([1, *target, *a, *b]);
                match transfer {
                    Transfer::None => row.push(0),
                    Transfer::Loan(h) => row.extend([1, handle(*h)]),
                    Transfer::Take(h) => row.extend([2, handle(*h)]),
                }
            }
            Step::If { condition, yes, no } => {
                row.extend([2, *condition]);
                arm(yes, row);
                arm(no, row);
            }
            Step::Repeat {
                count,
                initial,
                captures,
            } => {
                row.extend([3, *count as usize, *initial]);
                arm(captures, row);
            }
            Step::Memory(m) => match *m {
                Memory::Create { owner, len, init } => {
                    row.extend([4, handle(owner), len.into(), init])
                }
                Memory::Borrow { owner, loan, mode } => {
                    row.extend([
                        5,
                        handle(owner),
                        handle(loan),
                        usize::from(mode == Mode::Write),
                    ]);
                }
                Memory::End(h) => row.extend([6, handle(h)]),
                Memory::Move { from, to } => row.extend([7, handle(from), handle(to)]),
                Memory::Drop(h) => row.extend([8, handle(h)]),
                Memory::Load { loan, index } => row.extend([9, handle(loan), index]),
                Memory::Store { loan, index, value } => {
                    row.extend([10, handle(loan), index, value])
                }
            },
        }
    }
}
