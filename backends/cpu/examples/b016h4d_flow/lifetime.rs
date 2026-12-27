use std::collections::{BTreeMap, BTreeSet};

use super::ir::{self, Memory, Step, Transfer};
use super::lower::AllocationError::{self, InvalidPlan};
use super::memory::{Place, Region};
use super::plan::{Block, Instruction};

#[derive(Debug)]
pub(super) struct Lifetimes {
    pub lengths: BTreeMap<usize, usize>,
    pub coexist: BTreeSet<(usize, usize)>,
}

impl Lifetimes {
    pub fn analyze(
        source: &ir::Block,
        checked: &Block<'_>,
        locals: &[Region],
    ) -> Result<Self, AllocationError> {
        let mut model = Self {
            lengths: BTreeMap::new(),
            coexist: BTreeSet::new(),
        };
        let mut live = BTreeSet::new();
        model.walk(source, checked, &mut live)?;
        if !live.is_empty() || model.lengths.len() != locals.len() {
            return Err(InvalidPlan);
        }
        for local in locals {
            model.length(*local)?;
        }
        Ok(model)
    }

    fn length(&self, region: Region) -> Result<(), AllocationError> {
        if region.len == 0 {
            return Err(InvalidPlan);
        }
        if let Place::Local(word) = region.place {
            if self.lengths.get(&word) != Some(&usize::from(region.len)) {
                return Err(InvalidPlan);
            }
        }
        Ok(())
    }

    fn access(&self, region: Region, live: &BTreeSet<usize>) -> Result<(), AllocationError> {
        self.length(region)?;
        if let Place::Local(word) = region.place {
            if !live.contains(&word) {
                return Err(InvalidPlan);
            }
        }
        Ok(())
    }

    fn release(&self, region: Region, live: &mut BTreeSet<usize>) -> Result<(), AllocationError> {
        self.access(region, live)?;
        if let Place::Local(word) = region.place {
            live.remove(&word);
        }
        Ok(())
    }

    fn walk(
        &mut self,
        source: &ir::Block,
        checked: &Block<'_>,
        live: &mut BTreeSet<usize>,
    ) -> Result<(), AllocationError> {
        if source.steps.len() != checked.steps.len() {
            return Err(InvalidPlan);
        }
        for (source, step) in source.steps.iter().zip(&checked.steps) {
            match (source, step) {
                (Step::Memory(Memory::Create { len, .. }), Instruction::Create { region, .. }) => {
                    let Place::Local(word) = region.place else {
                        return Err(InvalidPlan);
                    };
                    if *len == 0
                        || *len != region.len
                        || self.lengths.insert(word, usize::from(*len)).is_some()
                    {
                        return Err(InvalidPlan);
                    }
                    for &other in live.iter() {
                        self.coexist.insert((word.min(other), word.max(other)));
                    }
                    if !live.insert(word) {
                        return Err(InvalidPlan);
                    }
                }
                (Step::Memory(Memory::Drop(_)), Instruction::Drop(region)) => {
                    self.release(*region, live)?;
                }
                (Step::Memory(Memory::Load { .. }), Instruction::Load { region, .. })
                | (Step::Memory(Memory::Store { .. }), Instruction::Store { region, .. }) => {
                    self.access(*region, live)?;
                }
                (
                    Step::Call {
                        target, transfer, ..
                    },
                    Instruction::Call {
                        target: lowered,
                        view,
                        ..
                    },
                ) if target == lowered => {
                    match (transfer, view) {
                        (Transfer::None, None) => {}
                        (Transfer::Loan(_), Some(region)) => self.access(*region, live)?,
                        // Synchronous call. The caller cannot create another local
                        // until the callee completes or unwinds the whole invocation.
                        (Transfer::Take(_), Some(region)) => self.release(*region, live)?,
                        _ => return Err(InvalidPlan),
                    }
                }
                (
                    Step::If { yes, no, .. },
                    Instruction::If {
                        yes: left,
                        no: right,
                        ..
                    },
                ) => {
                    let mut other = live.clone();
                    self.walk(&yes.body, &left.body, live)?;
                    self.walk(&no.body, &right.body, &mut other)?;
                    if *live != other {
                        return Err(InvalidPlan);
                    }
                }
                (
                    Step::Repeat {
                        count, captures, ..
                    },
                    Instruction::Repeat {
                        count: lowered,
                        captures: body,
                        ..
                    },
                ) if count == lowered => {
                    let mut other = live.clone();
                    self.walk(&captures.body, &body.body, &mut other)?;
                    if *live != other {
                        return Err(InvalidPlan);
                    }
                }
                (Step::Expr { .. }, Instruction::Expr { .. })
                | (
                    Step::Memory(Memory::Borrow { .. } | Memory::End(_) | Memory::Move { .. }),
                    Instruction::Ownership,
                ) => {}
                _ => return Err(InvalidPlan),
            }
        }
        Ok(())
    }
}
