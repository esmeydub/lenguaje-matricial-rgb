use crate::b016h1_ir::{self as h1, Type};

pub struct Function {
    pub module: u8,
    pub public: bool,
    pub body: Block,
}

/// Value indices are local: parameters first, followed by one result per step.
pub struct Block {
    pub params: Vec<Type>,
    pub steps: Vec<Step>,
    pub output: usize,
}

pub struct Arm {
    pub args: Vec<usize>,
    pub body: Block,
}

pub enum Step {
    Expr {
        args: Vec<usize>,
        body: h1::Function,
    },
    Call {
        target: usize,
        args: [usize; 2],
    },
    If {
        condition: usize,
        yes: Arm,
        no: Arm,
    },
    Repeat {
        count: u32,
        initial: usize,
        captures: Arm,
    },
}

#[derive(Debug, PartialEq, Eq)]
pub enum Error {
    Limit,
    Reference,
    Type,
    Target,
    CallOrder,
    Visibility,
    Stack,
}
