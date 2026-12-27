pub mod negative;

use crate::b016h1_ir::{
    Function as Expr, Node, Op,
    Type::{self, Bool, U24},
};
use crate::b016h4c2_flow::{
    Arm, Block, Function, Handle, Interface, Memory, Mode, Step, Transfer, IMPORT,
};
use Memory::*;
use Mode::{Read, Write};
use Op::*;

const O: Handle = Handle(0, 1);
const MOVED: Handle = Handle(0, 2);
const NEW: Handle = Handle(0, 3);
const L: Handle = Handle(0, 1);
const R: Handle = Handle(1, 1);
const BRANCH_L: Handle = Handle(0, 2);
const BRANCH_R: Handle = Handle(1, 2);
const ITER_L: Handle = Handle(0, 3);

fn block(params: &[Type], steps: Vec<Step>, output: usize) -> Block {
    Block {
        params: params.to_vec(),
        steps,
        output,
    }
}

fn function(
    module: u8,
    public: bool,
    memory: Interface,
    steps: Vec<Step>,
    output: usize,
) -> Function {
    Function {
        module,
        public,
        memory,
        body: block(&[U24, U24], steps, output),
    }
}

fn root(steps: Vec<Step>, output: usize) -> Function {
    function(1, true, Interface::Scalar, steps, output)
}

fn arm(args: &[usize], steps: Vec<Step>, output: usize) -> Arm {
    Arm {
        args: args.to_vec(),
        body: block(&[U24, U24], steps, output),
    }
}

fn expr(args: &[usize], nodes: &[(Type, Op)], ret: Type) -> Step {
    let params = vec![U24; args.len()];
    let mut source: Vec<_> = (0..args.len())
        .map(|i| Node {
            ty: U24,
            op: Input(i as u8),
        })
        .collect();
    source.extend(nodes.iter().map(|&(ty, op)| Node { ty, op }));
    Step::Expr {
        args: args.to_vec(),
        body: Expr::new(&params, &source, source.len() - 1, ret).unwrap(),
    }
}

fn mem(command: Memory) -> Step {
    Step::Memory(command)
}

fn create(owner: Handle) -> Step {
    mem(Create {
        owner,
        len: 4,
        init: 0,
    })
}

fn borrow(owner: Handle, loan: Handle, mode: Mode) -> Step {
    mem(Borrow { owner, loan, mode })
}

fn call(target: usize, args: [usize; 2], transfer: Transfer) -> Step {
    Step::Call {
        target,
        args,
        transfer,
    }
}

pub fn functions() -> Vec<Function> {
    let reader = function(
        1,
        false,
        Interface::Loan(Read, 4),
        vec![mem(Load {
            loan: IMPORT,
            index: 1,
        })],
        2,
    );
    let writer = function(
        1,
        false,
        Interface::Loan(Write, 4),
        vec![
            mem(Store {
                loan: IMPORT,
                index: 1,
                value: 0,
            }),
            mem(Load {
                loan: IMPORT,
                index: 1,
            }),
        ],
        2,
    );
    let taken = function(
        1,
        false,
        Interface::Take(4),
        vec![
            borrow(IMPORT, L, Write),
            mem(Store {
                loan: L,
                index: 1,
                value: 0,
            }),
            expr(&[0, 1], &[(U24, Div(0, 1))], U24),
            mem(End(L)),
            mem(Drop(IMPORT)),
        ],
        2,
    );
    let flow = root(
        vec![
            create(O),
            borrow(O, L, Read),
            borrow(O, R, Read),
            mem(Load { loan: L, index: 1 }),
            call(0, [0, 1], Transfer::Loan(R)),
            mem(End(L)),
            mem(End(R)),
            mem(Move { from: O, to: MOVED }),
            expr(&[2, 1], &[(Bool, Lt(0, 1))], Bool),
            Step::If {
                condition: 4,
                yes: arm(
                    &[3, 1],
                    vec![
                        borrow(MOVED, BRANCH_L, Write),
                        call(1, [1, 1], Transfer::Loan(BRANCH_L)),
                        mem(End(BRANCH_L)),
                    ],
                    2,
                ),
                no: arm(
                    &[3, 1],
                    vec![
                        borrow(MOVED, BRANCH_R, Read),
                        call(0, [0, 1], Transfer::Loan(BRANCH_R)),
                        mem(End(BRANCH_R)),
                    ],
                    2,
                ),
            },
            Step::Repeat {
                count: 2,
                initial: 5,
                captures: arm(
                    &[1],
                    vec![
                        borrow(MOVED, ITER_L, Write),
                        expr(&[0], &[(U24, Const(1)), (U24, Add(0, 1))], U24),
                        call(1, [2, 1], Transfer::Loan(ITER_L)),
                        mem(End(ITER_L)),
                    ],
                    3,
                ),
            },
            mem(Drop(MOVED)),
        ],
        6,
    );
    let transfer = root(
        vec![
            create(O),
            mem(Move { from: O, to: MOVED }),
            call(2, [0, 1], Transfer::Take(MOVED)),
            mem(Create {
                owner: NEW,
                len: 4,
                init: 2,
            }),
            borrow(NEW, L, Read),
            mem(Load { loan: L, index: 1 }),
            mem(End(L)),
            mem(Drop(NEW)),
        ],
        3,
    );
    let lazy = root(
        vec![
            create(O),
            expr(&[1], &[(U24, Const(4)), (Bool, Lt(0, 1))], Bool),
            Step::If {
                condition: 2,
                yes: arm(
                    &[0, 1],
                    vec![
                        borrow(O, L, Read),
                        call(0, [0, 1], Transfer::Loan(L)),
                        mem(End(L)),
                    ],
                    2,
                ),
                no: arm(&[0, 1], vec![], 0),
            },
            mem(Drop(O)),
        ],
        3,
    );
    let cycle = |count| {
        root(
            vec![
                create(O),
                Step::Repeat {
                    count,
                    initial: 0,
                    captures: arm(
                        &[1],
                        vec![
                            borrow(O, L, Read),
                            mem(Load { loan: L, index: 1 }),
                            mem(End(L)),
                        ],
                        2,
                    ),
                },
                mem(Drop(O)),
            ],
            2,
        )
    };
    let relay = function(
        1,
        false,
        Interface::Take(4),
        vec![call(2, [0, 1], Transfer::Take(IMPORT))],
        2,
    );
    let nested = root(vec![create(O), call(8, [0, 1], Transfer::Take(O))], 2);
    let iteration_local = root(
        vec![Step::Repeat {
            count: 2,
            initial: 0,
            captures: arm(
                &[1],
                vec![
                    create(O),
                    borrow(O, L, Write),
                    expr(&[0], &[(U24, Const(1)), (U24, Add(0, 1))], U24),
                    mem(Store {
                        loan: L,
                        index: 1,
                        value: 2,
                    }),
                    mem(Load { loan: L, index: 1 }),
                    mem(End(L)),
                    mem(Drop(O)),
                ],
                3,
            ),
        }],
        2,
    );
    let maximum_region = root(
        vec![
            mem(Create {
                owner: O,
                len: 255,
                init: 0,
            }),
            borrow(O, L, Read),
            mem(Load { loan: L, index: 1 }),
            mem(End(L)),
            mem(Drop(O)),
        ],
        2,
    );
    vec![
        reader,
        writer,
        taken,
        flow,
        transfer,
        lazy,
        cycle(0),
        cycle(4096),
        relay,
        nested,
        iteration_local,
        maximum_region,
    ]
}
