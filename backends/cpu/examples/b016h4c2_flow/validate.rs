use super::{
    emit, ir,
    memory::{self, Place, Region, State},
    plan,
};
use crate::b016h1_ir::Type::{self, Bool, U24};
use ir::{Error, Handle, Interface, Memory, Step};
use plan::{Instruction, Slot};
use std::collections::BTreeSet;

const MAX_FUNCTIONS: usize = 64;
const MAX_DEPTH: usize = 16;
const MAX_CALLS: usize = 64;
const MAX_WORDS: usize = 8192;
const MAX_ANALYSIS_STEPS: usize = 4096;
const MAX_ITERATIONS: u32 = 4096;

pub struct Program<'a>(Vec<plan::Function<'a>>);

impl<'a> Program<'a> {
    pub fn new(
        functions: &'a [ir::Function],
        stack_budget: usize,
        memory_budget: usize,
    ) -> Result<Self, Error> {
        if functions.is_empty() || functions.len() > MAX_FUNCTIONS {
            return Err(Error::Limit);
        }
        let mut checked = Vec::with_capacity(functions.len());
        for (id, function) in functions.iter().enumerate() {
            if function.public && function.memory != Interface::Scalar {
                return Err(Error::Interface);
            }
            let mut state = State::entry(function.memory)?;
            let mut planner = Planner {
                functions,
                id,
                checked: &checked,
                words: 4,
                locals: Vec::new(),
                owners: BTreeSet::new(),
                loans: BTreeSet::new(),
                analysis: MAX_ANALYSIS_STEPS,
                calls: 0,
                depth: 1,
                callee_stack: 0,
                callee_memory: 0,
            };
            let body = planner.block(&function.body, &[U24, U24], &mut state, 1)?;
            if body.result.ty != U24 {
                return Err(Error::Type);
            }
            if state != State::exit(function.memory)? {
                return Err(Error::Escape);
            }
            let frame = (planner.words * 4).next_multiple_of(16) + 8;
            let stack = 8 + frame + planner.callee_stack;
            let memory = planner
                .locals
                .iter()
                .map(|r| usize::from(r.len) * 4)
                .sum::<usize>()
                + planner.callee_memory;
            if planner.depth > MAX_DEPTH {
                return Err(Error::Limit);
            }
            if stack + 16 > stack_budget {
                return Err(Error::Stack);
            }
            if memory > memory_budget {
                return Err(Error::MemoryBudget);
            }
            checked.push(plan::Function {
                public: function.public,
                interface: function.memory,
                body,
                frame,
                locals: planner.locals,
                depth: planner.depth,
                stack,
                memory,
            });
        }
        Ok(Self(checked))
    }

    pub fn assembly(&self) -> String {
        emit::assembly(&self.0)
    }
}

struct Planner<'a, 'p> {
    functions: &'a [ir::Function],
    id: usize,
    checked: &'p [plan::Function<'a>],
    words: usize,
    locals: Vec<Region>,
    owners: BTreeSet<Handle>,
    loans: BTreeSet<Handle>,
    analysis: usize,
    calls: usize,
    depth: usize,
    callee_stack: usize,
    callee_memory: usize,
}

impl<'a> Planner<'a, '_> {
    fn reserve(&mut self, words: usize) -> Result<usize, Error> {
        let start = self.words;
        self.words += words;
        if self.words > MAX_WORDS {
            return Err(Error::Limit);
        }
        Ok(start)
    }

    fn slot(&mut self, ty: Type) -> Result<Slot, Error> {
        Ok(Slot {
            word: self.reserve(1)?,
            ty,
        })
    }

    fn block(
        &mut self,
        block: &'a ir::Block,
        types: &[Type],
        state: &mut State,
        depth: usize,
    ) -> Result<plan::Block<'a>, Error> {
        if depth > MAX_DEPTH || types.len() > 16 || block.steps.len() > self.analysis {
            return Err(Error::Limit);
        }
        if block.params != types {
            return Err(Error::Type);
        }
        let params: Vec<_> = types
            .iter()
            .map(|&ty| self.slot(ty))
            .collect::<Result<_, _>>()?;
        let mut values = params.clone();
        let mut steps = Vec::with_capacity(block.steps.len());
        for step in &block.steps {
            self.analysis = self.analysis.checked_sub(1).ok_or(Error::Limit)?;
            let (instruction, result) = self.step(step, &values, state, depth)?;
            steps.push(instruction);
            values.extend(result);
        }
        Ok(plan::Block {
            params,
            steps,
            result: get(&values, block.output)?,
        })
    }

    fn arm(
        &mut self,
        arm: &'a ir::Arm,
        values: &[Slot],
        initial: Option<Type>,
        state: &mut State,
        depth: usize,
    ) -> Result<plan::Arm<'a>, Error> {
        let args = inputs(values, &arm.args)?;
        let types: Vec<_> = initial
            .into_iter()
            .chain(args.iter().map(|arg| arg.ty))
            .collect();
        Ok(plan::Arm {
            args,
            body: self.block(&arm.body, &types, state, depth + 1)?,
        })
    }

    fn step(
        &mut self,
        step: &'a Step,
        values: &[Slot],
        state: &mut State,
        depth: usize,
    ) -> Result<(Instruction<'a>, Option<Slot>), Error> {
        Ok(match step {
            Step::Expr { args, body } => {
                let mut slots = inputs(values, args)?;
                if slots.iter().map(|v| v.ty).ne(body.params().iter().copied()) {
                    return Err(Error::Type);
                }
                for node in &body.nodes()[slots.len()..] {
                    slots.push(self.slot(node.ty)?);
                }
                let result = self.slot(slots[body.output()].ty)?;
                (
                    Instruction::Expr {
                        body,
                        slots,
                        result,
                    },
                    Some(result),
                )
            }
            Step::Memory(command) => self.memory(*command, values, state)?,
            Step::Call {
                target,
                args,
                transfer,
            } => {
                let callee = self.functions.get(*target).ok_or(Error::Target)?;
                if *target >= self.id {
                    return Err(Error::CallOrder);
                }
                if callee.module != self.functions[self.id].module && !callee.public {
                    return Err(Error::Visibility);
                }
                self.calls += 1;
                if self.calls > MAX_CALLS {
                    return Err(Error::Limit);
                }
                let args = [typed(values, args[0], U24)?, typed(values, args[1], U24)?];
                let view = state.transfer(*transfer, callee.memory)?;
                let checked = &self.checked[*target];
                self.depth = self.depth.max(1 + checked.depth);
                self.callee_stack = self.callee_stack.max(checked.stack);
                self.callee_memory = self.callee_memory.max(checked.memory);
                let result = self.slot(U24)?;
                (
                    Instruction::Call {
                        target: *target,
                        args,
                        view,
                        result,
                    },
                    Some(result),
                )
            }
            Step::If { condition, yes, no } => {
                let condition = typed(values, *condition, Bool)?;
                let mut alternative = state.clone();
                let yes = self.arm(yes, values, None, state, depth)?;
                let no = self.arm(no, values, None, &mut alternative, depth)?;
                if *state != alternative {
                    return Err(Error::Join);
                }
                if yes.body.result.ty != no.body.result.ty {
                    return Err(Error::Type);
                }
                let result = self.slot(yes.body.result.ty)?;
                (
                    Instruction::If {
                        condition,
                        yes,
                        no,
                        result,
                    },
                    Some(result),
                )
            }
            Step::Repeat {
                count,
                initial,
                captures,
            } => {
                if *count > MAX_ITERATIONS {
                    return Err(Error::Limit);
                }
                let initial = get(values, *initial)?;
                let mut exit = state.clone();
                let captures = self.arm(captures, values, Some(initial.ty), &mut exit, depth)?;
                if exit != *state {
                    return Err(Error::Backedge);
                }
                if captures.body.result.ty != initial.ty {
                    return Err(Error::Type);
                }
                let result = self.slot(initial.ty)?;
                let counter = self.slot(U24)?;
                (
                    Instruction::Repeat {
                        count: *count,
                        counter,
                        initial,
                        captures,
                        result,
                    },
                    Some(result),
                )
            }
        })
    }

    fn memory(
        &mut self,
        command: Memory,
        values: &[Slot],
        state: &mut State,
    ) -> Result<(Instruction<'a>, Option<Slot>), Error> {
        let step = match command {
            Memory::Create { owner, len, init } => {
                if len == 0 {
                    return Err(Error::Interface);
                }
                declare(&mut self.owners, owner)?;
                let init = typed(values, init, U24)?;
                let region = Region {
                    place: Place::Local(self.reserve(len.into())?),
                    len,
                };
                state.create(owner, region)?;
                self.locals.push(region);
                Instruction::Create { region, init }
            }
            Memory::Borrow { owner, loan, mode } => {
                declare(&mut self.loans, loan)?;
                state.borrow(owner, loan, mode)?;
                Instruction::Ownership
            }
            Memory::End(loan) => {
                state.end(loan)?;
                Instruction::Ownership
            }
            Memory::Move { from, to } => {
                declare(&mut self.owners, to)?;
                let region = state.consume(from)?;
                state.create(to, region)?;
                Instruction::Ownership
            }
            Memory::Drop(owner) => Instruction::Drop(state.consume(owner)?),
            Memory::Load { loan, index } => {
                let region = state.access(loan, false)?;
                let index = typed(values, index, U24)?;
                let result = self.slot(U24)?;
                return Ok((
                    Instruction::Load {
                        region,
                        index,
                        result,
                    },
                    Some(result),
                ));
            }
            Memory::Store { loan, index, value } => {
                let region = state.access(loan, true)?;
                Instruction::Store {
                    region,
                    index: typed(values, index, U24)?,
                    value: typed(values, value, U24)?,
                }
            }
        };
        Ok((step, None))
    }
}

fn declare(table: &mut BTreeSet<Handle>, id: Handle) -> Result<(), Error> {
    if id.0 as usize >= memory::HANDLES || id.1 == 0 || !table.insert(id) {
        return Err(Error::Generation);
    }
    Ok(())
}

fn get(values: &[Slot], index: usize) -> Result<Slot, Error> {
    values.get(index).copied().ok_or(Error::Reference)
}

fn typed(values: &[Slot], index: usize, ty: Type) -> Result<Slot, Error> {
    let result = get(values, index)?;
    if result.ty != ty {
        return Err(Error::Type);
    }
    Ok(result)
}

fn inputs(values: &[Slot], args: &[usize]) -> Result<Vec<Slot>, Error> {
    if args.len() > 16 {
        return Err(Error::Limit);
    }
    args.iter().map(|&i| get(values, i)).collect()
}
