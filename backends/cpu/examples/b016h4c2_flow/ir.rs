use crate::b016h1_ir::{Function as Expr, Type};

#[derive(Clone, Copy, Debug, Eq, Ord, PartialEq, PartialOrd)]
pub struct Handle(pub u8, pub u16);

pub const IMPORT: Handle = Handle(0, 0);
pub const MAX_FUEL: u32 = 1_000_000;

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Mode {
    Read,
    Write,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Interface {
    Scalar,
    Loan(Mode, u8),
    Take(u8),
}

pub struct Function {
    pub module: u8,
    pub public: bool,
    pub memory: Interface,
    pub body: Block,
}

pub struct Block {
    pub params: Vec<Type>,
    pub steps: Vec<Step>,
    /// Indices name parameters followed by scalar-producing steps.
    pub output: usize,
}

pub struct Arm {
    pub args: Vec<usize>,
    pub body: Block,
}

#[derive(Clone, Copy)]
pub enum Transfer {
    None,
    Loan(Handle),
    Take(Handle),
}

pub enum Step {
    Expr {
        args: Vec<usize>,
        body: Expr,
    },
    Memory(Memory),
    Call {
        target: usize,
        args: [usize; 2],
        transfer: Transfer,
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

#[derive(Clone, Copy)]
pub enum Memory {
    Create {
        owner: Handle,
        len: u8,
        init: usize,
    },
    Borrow {
        owner: Handle,
        loan: Handle,
        mode: Mode,
    },
    End(Handle),
    Move {
        from: Handle,
        to: Handle,
    },
    Drop(Handle),
    Load {
        loan: Handle,
        index: usize,
    },
    Store {
        loan: Handle,
        index: usize,
        value: usize,
    },
}

#[derive(Debug, PartialEq, Eq)]
pub enum Error {
    Limit,
    Type,
    Reference,
    Target,
    CallOrder,
    Visibility,
    Stack,
    MemoryBudget,
    Interface,
    Lifetime,
    Generation,
    Permission,
    Join,
    Backedge,
    Escape,
}
