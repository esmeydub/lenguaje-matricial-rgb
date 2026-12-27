use super::emit;
use super::ir::{Arm, Block, Error, Function, Step};
use super::plan::{PlanArm, PlanBlock, PlanFunction, PlanStep, Value};
use crate::b016h1_ir::Type::{self, Bool, U24};

const MAX_ITERATIONS: u32 = 4096;
const MAX_DEPTH: usize = 16;
const MAX_FUNCTIONS: usize = 64;
const MAX_CALLS: usize = 64;
const MAX_SLOTS: usize = 1024;

/// Only this constructor can produce the plan consumed by the emitter.
pub struct Program<'a>(Vec<PlanFunction<'a>>);

impl<'a> Program<'a> {
    pub fn new(functions: &'a [Function], stack_budget: usize) -> Result<Self, Error> {
        if functions.is_empty() || functions.len() > MAX_FUNCTIONS {
            return Err(Error::Limit);
        }
        let mut plans = Vec::with_capacity(functions.len());
        for (id, function) in functions.iter().enumerate() {
            // Slot zero stores the internal pointer to the entry's fuel.
            let mut planner = Planner {
                functions,
                id,
                previous: &plans,
                slots: 2,
                calls: 0,
                depth: 1,
                callee_stack: 0,
            };
            let body = planner.block(&function.body, &[U24, U24], 1)?;
            if body.result.ty != U24 {
                return Err(Error::Type);
            }
            let frame = (planner.slots * 4).next_multiple_of(16) + 8;
            let depth = planner.depth;
            let stack = 8 + frame + planner.callee_stack;
            // The public entry adds its return address and eight-byte frame.
            if depth > MAX_DEPTH {
                return Err(Error::Limit);
            }
            if stack + 16 > stack_budget {
                return Err(Error::Stack);
            }
            plans.push(PlanFunction {
                public: function.public,
                body,
                frame,
                depth,
                stack,
            });
        }
        Ok(Self(plans))
    }

    pub fn assembly(&self) -> String {
        emit::assembly(&self.0)
    }
}

struct Planner<'a, 'p> {
    functions: &'a [Function],
    id: usize,
    previous: &'p [PlanFunction<'a>],
    slots: usize,
    calls: usize,
    depth: usize,
    callee_stack: usize,
}

impl<'a> Planner<'a, '_> {
    fn slot(&mut self, ty: Type) -> Result<Value, Error> {
        // Two four-byte slots are reserved for the internal eight-byte pointer.
        let slot = self.slots;
        if slot >= MAX_SLOTS {
            return Err(Error::Limit);
        }
        self.slots += 1;
        Ok(Value { slot, ty })
    }

    fn block(
        &mut self,
        block: &'a Block,
        types: &[Type],
        depth: usize,
    ) -> Result<PlanBlock<'a>, Error> {
        if depth > MAX_DEPTH || block.steps.len() >= MAX_SLOTS || types.len() > 16 {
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
            let (ty, planned) = self.step(step, &values, depth)?;
            let result = self.slot(ty)?;
            values.push(result);
            steps.push((result, planned));
        }
        Ok(PlanBlock {
            params,
            steps,
            result: value(&values, block.output)?,
        })
    }

    fn arm(
        &mut self,
        arm: &'a Arm,
        values: &[Value],
        state: Option<Type>,
        depth: usize,
    ) -> Result<PlanArm<'a>, Error> {
        let args = arguments(values, &arm.args)?;
        let types: Vec<_> = state
            .into_iter()
            .chain(args.iter().map(|arg| arg.ty))
            .collect();
        Ok(PlanArm {
            args,
            body: self.block(&arm.body, &types, depth + 1)?,
        })
    }

    fn step(
        &mut self,
        step: &'a Step,
        values: &[Value],
        depth: usize,
    ) -> Result<(Type, PlanStep<'a>), Error> {
        Ok(match step {
            Step::Expr { args, body } => {
                let mut slots = arguments(values, args)?;
                if slots.iter().map(|v| v.ty).ne(body.params().iter().copied()) {
                    return Err(Error::Type);
                }
                for node in &body.nodes()[slots.len()..] {
                    slots.push(self.slot(node.ty)?);
                }
                (slots[body.output()].ty, PlanStep::Expr { slots, body })
            }
            Step::Call { target, args } => {
                let callee = self.functions.get(*target).ok_or(Error::Target)?;
                if *target >= self.id {
                    return Err(Error::CallOrder);
                }
                if callee.module != self.functions[self.id].module && !callee.public {
                    return Err(Error::Visibility);
                }
                let args = [value(values, args[0])?, value(values, args[1])?];
                if args.iter().any(|arg| arg.ty != U24) {
                    return Err(Error::Type);
                }
                self.calls += 1;
                if self.calls > MAX_CALLS {
                    return Err(Error::Limit);
                }
                let callee = &self.previous[*target];
                self.depth = self.depth.max(1 + callee.depth);
                self.callee_stack = self.callee_stack.max(callee.stack);
                (
                    U24,
                    PlanStep::Call {
                        target: *target,
                        args,
                    },
                )
            }
            Step::If { condition, yes, no } => {
                let condition = value(values, *condition)?;
                if condition.ty != Bool {
                    return Err(Error::Type);
                }
                let yes = self.arm(yes, values, None, depth)?;
                let no = self.arm(no, values, None, depth)?;
                if yes.body.result.ty != no.body.result.ty {
                    return Err(Error::Type);
                }
                (yes.body.result.ty, PlanStep::If { condition, yes, no })
            }
            Step::Repeat {
                count,
                initial,
                captures,
            } => {
                if *count > MAX_ITERATIONS {
                    return Err(Error::Limit);
                }
                let initial = value(values, *initial)?;
                let captures = self.arm(captures, values, Some(initial.ty), depth)?;
                if captures.body.result.ty != initial.ty {
                    return Err(Error::Type);
                }
                (
                    initial.ty,
                    PlanStep::Repeat {
                        count: *count,
                        counter: self.slot(U24)?,
                        initial,
                        captures,
                    },
                )
            }
        })
    }
}

fn value(values: &[Value], index: usize) -> Result<Value, Error> {
    values.get(index).copied().ok_or(Error::Reference)
}

fn arguments(values: &[Value], args: &[usize]) -> Result<Vec<Value>, Error> {
    if args.len() > 16 {
        return Err(Error::Limit);
    }
    args.iter().map(|&index| value(values, index)).collect()
}
