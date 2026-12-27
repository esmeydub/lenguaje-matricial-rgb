use crate::b016h1_ir::{self as h1, Type};

#[derive(Clone, Copy)]
pub(super) struct Value {
    pub(super) slot: usize,
    pub(super) ty: Type,
}

pub(super) struct PlanBlock<'a> {
    pub(super) params: Vec<Value>,
    pub(super) steps: Vec<(Value, PlanStep<'a>)>,
    pub(super) result: Value,
}

pub(super) struct PlanArm<'a> {
    pub(super) args: Vec<Value>,
    pub(super) body: PlanBlock<'a>,
}

pub(super) enum PlanStep<'a> {
    Expr {
        slots: Vec<Value>,
        body: &'a h1::Function,
    },
    Call {
        target: usize,
        args: [Value; 2],
    },
    If {
        condition: Value,
        yes: PlanArm<'a>,
        no: PlanArm<'a>,
    },
    Repeat {
        count: u32,
        counter: Value,
        initial: Value,
        captures: PlanArm<'a>,
    },
}

pub(super) struct PlanFunction<'a> {
    pub(super) public: bool,
    pub(super) body: PlanBlock<'a>,
    pub(super) frame: usize,
    pub(super) depth: usize,
    pub(super) stack: usize,
}
