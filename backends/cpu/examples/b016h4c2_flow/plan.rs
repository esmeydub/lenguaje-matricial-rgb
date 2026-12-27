use super::ir::Interface;
use super::memory::Region;
use crate::b016h1_ir::{Function as Expr, Type};

#[derive(Clone, Copy)]
pub struct Slot {
    pub word: usize,
    pub ty: Type,
}

pub struct Block<'a> {
    pub params: Vec<Slot>,
    pub steps: Vec<Instruction<'a>>,
    pub result: Slot,
}

pub struct Arm<'a> {
    pub args: Vec<Slot>,
    pub body: Block<'a>,
}

pub enum Instruction<'a> {
    Expr {
        body: &'a Expr,
        slots: Vec<Slot>,
        result: Slot,
    },
    Create {
        region: Region,
        init: Slot,
    },
    Drop(Region),
    Load {
        region: Region,
        index: Slot,
        result: Slot,
    },
    Store {
        region: Region,
        index: Slot,
        value: Slot,
    },
    Ownership,
    Call {
        target: usize,
        args: [Slot; 2],
        view: Option<Region>,
        result: Slot,
    },
    If {
        condition: Slot,
        yes: Arm<'a>,
        no: Arm<'a>,
        result: Slot,
    },
    Repeat {
        count: u32,
        counter: Slot,
        initial: Slot,
        captures: Arm<'a>,
        result: Slot,
    },
}

pub struct Function<'a> {
    pub public: bool,
    pub interface: Interface,
    pub body: Block<'a>,
    pub frame: usize,
    pub locals: Vec<Region>,
    pub depth: usize,
    pub stack: usize,
    pub memory: usize,
}
