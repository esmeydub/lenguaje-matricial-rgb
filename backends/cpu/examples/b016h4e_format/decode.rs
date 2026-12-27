use crate::b016h1_ir::{self as scalar, Node, Op, Type};
use crate::b016h4d_flow::{Arm, Block, Function, Handle, Interface, Memory, Mode, Step, Transfer};

use super::{crc32, word, Error, Image, HEADER, MAGIC, MAX_FILE, MAX_FUNCTIONS, MAX_WIDTH};

pub fn decode(source: &[u8]) -> Result<Image, Error> {
    if !(HEADER + 4..=MAX_FILE).contains(&source.len()) || &source[..8] != MAGIC {
        return Err(Error::Header);
    }
    let field = |at| usize::from(u16::from_le_bytes([source[at], source[at + 1]]));
    let (width, count, entry) = (field(8), field(10), field(12));
    if field(14) != 0
        || !(1..=MAX_WIDTH).contains(&width)
        || !(1..=MAX_FUNCTIONS).contains(&count)
        || entry >= count
        || source.len() != HEADER + width * count * 3 + 4
    {
        return Err(Error::Geometry);
    }
    let (body, trailer) = source.split_at(source.len() - 4);
    if crc32(body).to_le_bytes() != trailer {
        return Err(Error::Integrity);
    }
    let mut functions = Vec::with_capacity(count);
    let mut widest = 0;
    for row in body[HEADER..].chunks_exact(width * 3) {
        let used = word(&row[..3]);
        if used == 0 || used >= width || row[(used + 1) * 3..].iter().any(|&byte| byte != 0) {
            return Err(Error::Geometry);
        }
        widest = widest.max(used + 1);
        let mut cells = Cells {
            pixels: row[3..(used + 1) * 3].chunks_exact(3),
            steps: 0,
        };
        functions.push(cells.function()?);
        if cells.pixels.len() != 0 {
            return Err(Error::Grammar);
        }
    }
    if widest != width || !functions[entry].public || functions[entry].memory != Interface::Scalar {
        return Err(Error::Geometry);
    }
    Ok(Image { entry, functions })
}

struct Cells<'a> {
    pixels: std::slice::ChunksExact<'a, u8>,
    steps: usize,
}

impl Cells<'_> {
    fn take(&mut self) -> Result<usize, Error> {
        self.pixels.next().map(word).ok_or(Error::Truncated)
    }

    fn byte(&mut self) -> Result<u8, Error> {
        u8::try_from(self.take()?).map_err(|_| Error::Value)
    }

    fn list<T>(
        &mut self,
        limit: usize,
        mut item: impl FnMut(&mut Self) -> Result<T, Error>,
    ) -> Result<Vec<T>, Error> {
        let count = self.take()?;
        if count > limit || count > self.pixels.len() {
            return Err(Error::Limit);
        }
        (0..count).map(|_| item(self)).collect()
    }

    fn ty(&mut self) -> Result<Type, Error> {
        match self.take()? {
            0 => Ok(Type::U24),
            1 => Ok(Type::Bool),
            _ => Err(Error::Value),
        }
    }

    fn handle(&mut self) -> Result<Handle, Error> {
        let id = self.take()?;
        Ok(Handle((id >> 16) as u8, id as u16))
    }

    fn mode(&mut self) -> Result<Mode, Error> {
        match self.take()? {
            0 => Ok(Mode::Read),
            1 => Ok(Mode::Write),
            _ => Err(Error::Value),
        }
    }

    fn function(&mut self) -> Result<Function, Error> {
        let module = self.byte()?;
        let public = match self.take()? {
            0 => false,
            1 => true,
            _ => return Err(Error::Value),
        };
        let tag = self.take()?;
        let len = self.byte()?;
        let memory = match (tag, len) {
            (0, 0) => Interface::Scalar,
            (1, 1..=255) => Interface::Loan(Mode::Read, len),
            (2, 1..=255) => Interface::Loan(Mode::Write, len),
            (3, 1..=255) => Interface::Take(len),
            _ => return Err(Error::Value),
        };
        Ok(Function {
            module,
            public,
            memory,
            body: self.block(1)?,
        })
    }

    fn block(&mut self, depth: usize) -> Result<Block, Error> {
        if depth > 16 {
            return Err(Error::Limit);
        }
        let params = self.list(16, Self::ty)?;
        let output = self.take()?;
        let steps = self.list(4096, |cells| {
            cells.steps += 1;
            if cells.steps > 4096 {
                return Err(Error::Limit);
            }
            cells.step(depth)
        })?;
        Ok(Block {
            params,
            steps,
            output,
        })
    }

    fn arm(&mut self, depth: usize) -> Result<Arm, Error> {
        Ok(Arm {
            args: self.list(16, Self::take)?,
            body: self.block(depth + 1)?,
        })
    }

    fn step(&mut self, depth: usize) -> Result<Step, Error> {
        let tag = self.take()?;
        Ok(match tag {
            0 => {
                let args = self.list(16, Self::take)?;
                let params = self.list(16, Self::ty)?;
                let output = self.take()?;
                let nodes = self.list(1024, Self::node)?;
                let ty = nodes.get(output).ok_or(Error::Grammar)?.ty;
                let body = scalar::Function::new(&params, &nodes, output, ty)
                    .map_err(|_| Error::Grammar)?;
                Step::Expr { args, body }
            }
            1 => {
                let target = self.take()?;
                let args = [self.take()?, self.take()?];
                let transfer = match self.take()? {
                    0 => Transfer::None,
                    1 => Transfer::Loan(self.handle()?),
                    2 => Transfer::Take(self.handle()?),
                    _ => return Err(Error::Value),
                };
                Step::Call {
                    target,
                    args,
                    transfer,
                }
            }
            2 => Step::If {
                condition: self.take()?,
                yes: self.arm(depth)?,
                no: self.arm(depth)?,
            },
            3 => Step::Repeat {
                count: self.take()?.try_into().map_err(|_| Error::Value)?,
                initial: self.take()?,
                captures: self.arm(depth)?,
            },
            4 => Step::Memory(Memory::Create {
                owner: self.handle()?,
                len: self.byte()?,
                init: self.take()?,
            }),
            5 => Step::Memory(Memory::Borrow {
                owner: self.handle()?,
                loan: self.handle()?,
                mode: self.mode()?,
            }),
            6 => Step::Memory(Memory::End(self.handle()?)),
            7 => Step::Memory(Memory::Move {
                from: self.handle()?,
                to: self.handle()?,
            }),
            8 => Step::Memory(Memory::Drop(self.handle()?)),
            9 => Step::Memory(Memory::Load {
                loan: self.handle()?,
                index: self.take()?,
            }),
            10 => Step::Memory(Memory::Store {
                loan: self.handle()?,
                index: self.take()?,
                value: self.take()?,
            }),
            _ => return Err(Error::Grammar),
        })
    }

    fn node(&mut self) -> Result<Node, Error> {
        let ty = self.ty()?;
        let tag = self.take()?;
        let op = match tag {
            0 => Op::Input(self.byte()?),
            1 => Op::Const(self.take()?.try_into().map_err(|_| Error::Value)?),
            2 => Op::Add(self.take()?, self.take()?),
            3 => Op::Sub(self.take()?, self.take()?),
            4 => Op::Mul(self.take()?, self.take()?),
            5 => Op::Div(self.take()?, self.take()?),
            6 => Op::Lt(self.take()?, self.take()?),
            7 => Op::Eq(self.take()?, self.take()?),
            8 => Op::Select(self.take()?, self.take()?, self.take()?),
            _ => return Err(Error::Grammar),
        };
        Ok(Node { ty, op })
    }
}
