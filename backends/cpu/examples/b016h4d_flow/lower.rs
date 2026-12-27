use super::layout::Layout;
use super::lifetime::Lifetimes;
use super::memory::{Place, Region};
use super::plan::{Arm, Block, Function, Instruction, Slot};
use super::{emit, ir, validate};

#[derive(Debug, PartialEq, Eq)]
pub enum AllocationError {
    C2(ir::Error),
    InvalidPlan,
    Interference,
    Stack,
    MemoryBudget,
}

#[derive(Debug)]
pub struct Stats {
    pub fixed_region_bytes: usize,
    pub region_bytes: usize,
    pub fixed_frame: usize,
    pub frame: usize,
    pub fixed_stack: usize,
    pub stack: usize,
    pub fixed_memory: usize,
    pub memory: usize,
    /// Absolute word offsets, in creation-site order.
    pub starts: Vec<usize>,
}

pub struct Allocated<'a> {
    functions: Vec<Function<'a>>,
    stats: Vec<Stats>,
}

impl<'a> Allocated<'a> {
    pub fn new(
        sources: &'a [ir::Function],
        stack_budget: usize,
        memory_budget: usize,
    ) -> Result<Self, AllocationError> {
        let fixed = validate::checked_fixed(sources).map_err(AllocationError::C2)?;
        let mut functions = Vec::with_capacity(fixed.len());
        let mut stats = Vec::with_capacity(fixed.len());
        for (mut function, source) in fixed.into_iter().zip(sources) {
            let model = Lifetimes::analyze(&source.body, &function.body, &function.locals)?;
            let layout = Layout::assign(&model)?;
            let mut mapper = Mapper::new(&model, &layout, function.frame, &functions)?;
            mapper.block(&mut function.body)?;
            let pool = mapper.scalar_words;
            let frame = ((pool + layout.words) * 4).next_multiple_of(16) + 8;
            let stack = 8 + frame + mapper.callee_stack;
            let memory = layout.words * 4 + mapper.callee_memory;
            if frame > function.frame || stack > function.stack || memory > function.memory {
                return Err(AllocationError::InvalidPlan);
            }
            if stack + 16 > stack_budget {
                return Err(AllocationError::Stack);
            }
            if memory > memory_budget {
                return Err(AllocationError::MemoryBudget);
            }
            let starts = layout.starts.values().map(|start| pool + start).collect();
            stats.push(Stats {
                fixed_region_bytes: model.lengths.values().sum::<usize>() * 4,
                region_bytes: layout.words * 4,
                fixed_frame: function.frame,
                frame,
                fixed_stack: function.stack,
                stack,
                fixed_memory: function.memory,
                memory,
                starts,
            });

            // Scrub the reserved pool in disjoint chunks, including any holes.
            // Individual Drop/Take cleanups still cover the exact region.
            function.locals = (0..layout.words)
                .step_by(255)
                .map(|offset| Region {
                    place: Place::Local(pool + offset),
                    len: (layout.words - offset).min(255) as u8,
                })
                .collect();
            function.frame = frame;
            function.stack = stack;
            function.memory = memory;
            functions.push(function);
        }
        Ok(Self { functions, stats })
    }

    pub fn assembly(&self) -> String {
        emit::assembly(&self.functions)
    }

    pub fn stats(&self) -> &[Stats] {
        &self.stats
    }
}

struct Mapper<'p, 'a> {
    layout: &'p Layout,
    slots: Vec<Option<usize>>,
    scalar_words: usize,
    callees: &'p [Function<'a>],
    callee_stack: usize,
    callee_memory: usize,
}

impl<'p, 'a> Mapper<'p, 'a> {
    fn new(
        model: &Lifetimes,
        layout: &'p Layout,
        frame: usize,
        callees: &'p [Function<'a>],
    ) -> Result<Self, AllocationError> {
        let words = (frame - 8) / 4;
        let mut occupied = vec![false; words];
        for (&start, &len) in &model.lengths {
            let interval = occupied
                .get_mut(start..start + len)
                .ok_or(AllocationError::InvalidPlan)?;
            if start < 4 || interval.iter().any(|&word| word) {
                return Err(AllocationError::InvalidPlan);
            }
            interval.fill(true);
        }
        let mut scalar_words = 0;
        let slots = occupied
            .into_iter()
            .map(|region| {
                if region {
                    None
                } else {
                    let word = scalar_words;
                    scalar_words += 1;
                    Some(word)
                }
            })
            .collect();
        Ok(Self {
            layout,
            slots,
            scalar_words,
            callees,
            callee_stack: 0,
            callee_memory: 0,
        })
    }

    fn slot(&self, slot: &mut Slot) -> Result<(), AllocationError> {
        if slot.word < 4 {
            return Err(AllocationError::InvalidPlan);
        }
        slot.word = self
            .slots
            .get(slot.word)
            .copied()
            .flatten()
            .ok_or(AllocationError::InvalidPlan)?;
        Ok(())
    }

    fn slots(&self, slots: &mut [Slot]) -> Result<(), AllocationError> {
        for slot in slots {
            self.slot(slot)?;
        }
        Ok(())
    }

    fn region(&self, region: &mut Region) -> Result<(), AllocationError> {
        if let Place::Local(word) = region.place {
            let start = *self
                .layout
                .starts
                .get(&word)
                .ok_or(AllocationError::InvalidPlan)?;
            if start + usize::from(region.len) > self.layout.words {
                return Err(AllocationError::InvalidPlan);
            }
            region.place = Place::Local(self.scalar_words + start);
        }
        Ok(())
    }

    fn arm(&mut self, arm: &mut Arm<'a>) -> Result<(), AllocationError> {
        self.slots(&mut arm.args)?;
        self.block(&mut arm.body)
    }

    fn block(&mut self, block: &mut Block<'a>) -> Result<(), AllocationError> {
        self.slots(&mut block.params)?;
        self.slot(&mut block.result)?;
        for step in &mut block.steps {
            match step {
                Instruction::Expr { slots, result, .. } => {
                    self.slots(slots)?;
                    self.slot(result)?;
                }
                Instruction::Create { region, init } => {
                    self.region(region)?;
                    self.slot(init)?;
                }
                Instruction::Drop(region) => self.region(region)?,
                Instruction::Load {
                    region,
                    index,
                    result,
                } => {
                    self.region(region)?;
                    self.slot(index)?;
                    self.slot(result)?;
                }
                Instruction::Store {
                    region,
                    index,
                    value,
                } => {
                    self.region(region)?;
                    self.slot(index)?;
                    self.slot(value)?;
                }
                Instruction::Ownership => {}
                Instruction::Call {
                    target,
                    args,
                    view,
                    result,
                } => {
                    let callee = self
                        .callees
                        .get(*target)
                        .ok_or(AllocationError::InvalidPlan)?;
                    self.callee_stack = self.callee_stack.max(callee.stack);
                    self.callee_memory = self.callee_memory.max(callee.memory);
                    self.slots(args)?;
                    if let Some(region) = view {
                        self.region(region)?;
                    }
                    self.slot(result)?;
                }
                Instruction::If {
                    condition,
                    yes,
                    no,
                    result,
                } => {
                    self.slot(condition)?;
                    self.arm(yes)?;
                    self.arm(no)?;
                    self.slot(result)?;
                }
                Instruction::Repeat {
                    counter,
                    initial,
                    captures,
                    result,
                    ..
                } => {
                    self.slot(counter)?;
                    self.slot(initial)?;
                    self.arm(captures)?;
                    self.slot(result)?;
                }
            }
        }
        Ok(())
    }
}
