use crate::b016h1_ir::{Function as Expr, Node, Op, Type};
use crate::b016h4d_flow::*;
use Memory::*;
use Mode::Read;
use Op::{Add, Const, Input, Lt};
use Type::{Bool, U24};

const A: Handle = Handle(0, 1);
const B: Handle = Handle(1, 1);
const C: Handle = Handle(1, 2);
const NEXT_A: Handle = Handle(0, 2);
const L: Handle = Handle(0, 1);
const NEXT_L: Handle = Handle(0, 2);

fn block(params: &[Type], steps: Vec<Step>, output: usize) -> Block {
    Block {
        params: params.to_vec(),
        steps,
        output,
    }
}

fn root(steps: Vec<Step>, output: usize) -> Function {
    Function {
        module: 1,
        public: true,
        memory: Interface::Scalar,
        body: block(&[U24, U24], steps, output),
    }
}

fn arm(args: Vec<usize>, steps: Vec<Step>, output: usize) -> Arm {
    Arm {
        body: block(&vec![U24; args.len()], steps, output),
        args,
    }
}

fn expr(args: &[usize], op: Op, ty: Type) -> Step {
    let params = vec![U24; args.len()];
    let mut nodes: Vec<_> = (0..args.len())
        .map(|i| Node {
            ty: U24,
            op: Input(i as u8),
        })
        .collect();
    nodes.push(Node { ty, op });
    Step::Expr {
        body: Expr::new(&params, &nodes, args.len(), ty).unwrap(),
        args: args.to_vec(),
    }
}

fn mem(step: Memory) -> Step {
    Step::Memory(step)
}
fn create(owner: Handle, len: u8, init: usize) -> Step {
    mem(Create { owner, len, init })
}
fn borrow(owner: Handle, loan: Handle) -> Step {
    mem(Borrow {
        owner,
        loan,
        mode: Read,
    })
}
fn load(loan: Handle, index: usize) -> Step {
    mem(Load { loan, index })
}

pub fn functions() -> Vec<Function> {
    let sequential = root(
        vec![
            create(A, 255, 0),
            borrow(A, L),
            load(L, 1),
            mem(End(L)),
            mem(Drop(A)),
            create(NEXT_A, 255, 1),
            borrow(NEXT_A, NEXT_L),
            load(NEXT_L, 1),
            mem(End(NEXT_L)),
            mem(Drop(NEXT_A)),
            expr(&[2, 3], Add(0, 1), U24),
        ],
        4,
    );
    let branch = |owner, loan, len, init| {
        arm(
            vec![0, 1, 2],
            vec![
                create(owner, len, init),
                borrow(owner, loan),
                load(loan, 2),
                mem(End(loan)),
                mem(Drop(owner)),
            ],
            3,
        )
    };
    let alternatives = root(
        vec![
            create(A, 32, 0),
            expr(&[], Const(0), U24),
            expr(&[0, 1], Lt(0, 1), Bool),
            Step::If {
                condition: 3,
                yes: branch(B, L, 64, 1),
                no: branch(C, NEXT_L, 96, 0),
            },
            borrow(A, Handle(0, 3)),
            load(Handle(0, 3), 2),
            mem(End(Handle(0, 3))),
            mem(Drop(A)),
            expr(&[4, 5], Add(0, 1), U24),
        ],
        6,
    );
    let loop_reuse = root(
        vec![
            create(A, 32, 0),
            expr(&[], Const(0), U24),
            Step::Repeat {
                count: 3,
                initial: 0,
                captures: Arm {
                    args: vec![1],
                    body: block(
                        &[U24, U24],
                        vec![
                            create(B, 96, 0),
                            borrow(B, L),
                            load(L, 1),
                            mem(End(L)),
                            mem(Drop(B)),
                        ],
                        2,
                    ),
                },
            },
            mem(Drop(A)),
            create(NEXT_A, 96, 3),
            borrow(NEXT_A, NEXT_L),
            load(NEXT_L, 2),
            mem(End(NEXT_L)),
            mem(Drop(NEXT_A)),
        ],
        4,
    );
    let simultaneous = root(
        vec![
            create(A, 4, 0),
            borrow(A, L),
            create(B, 4, 1),
            Step::Call {
                target: 0,
                args: [0, 1],
                transfer: Transfer::Loan(L),
            },
            mem(End(L)),
            mem(Drop(A)),
            borrow(B, NEXT_L),
            load(NEXT_L, 1),
            mem(End(NEXT_L)),
            mem(Drop(B)),
            expr(&[2, 3], Add(0, 1), U24),
        ],
        4,
    );
    let [callee, caller] = stack_pair(16);
    vec![
        sequential,
        alternatives,
        loop_reuse,
        simultaneous,
        callee,
        caller,
    ]
}

fn stack_pair(target: usize) -> [Function; 2] {
    let mut callee = root(
        vec![
            create(A, 24, 0),
            borrow(A, L),
            load(L, 1),
            mem(End(L)),
            mem(Drop(A)),
        ],
        2,
    );
    callee.public = false;
    let caller = root(
        vec![
            create(A, 20, 1),
            borrow(A, L),
            Step::Call {
                target,
                args: [0, 1],
                transfer: Transfer::None,
            },
            expr(&[], Const(0), U24),
            load(L, 3),
            mem(End(L)),
            mem(Drop(A)),
            expr(&[2, 4], Add(0, 1), U24),
        ],
        5,
    );
    [callee, caller]
}

pub fn check(sources: &[Function], allocated: &Allocated<'_>) {
    let stats = allocated.stats();
    let moved = &stats[4];
    assert_eq!(
        moved.starts[0], moved.starts[1],
        "slot released when the consuming call returns"
    );
    let seq = &stats[12];
    assert_eq!(seq.starts[0], seq.starts[1]);
    assert_eq!((seq.fixed_region_bytes, seq.region_bytes), (2040, 1020));
    let branches = &stats[13];
    assert_ne!(
        branches.starts[0], branches.starts[1],
        "parent is still live across both arms"
    );
    assert_eq!(branches.starts[1], branches.starts[2]);
    assert_eq!(
        (branches.fixed_region_bytes, branches.region_bytes),
        (768, 512)
    );
    let repeat = &stats[14];
    assert_ne!(repeat.starts[0], repeat.starts[1]);
    assert_eq!(
        repeat.starts[0], repeat.starts[2],
        "slot released after backedge"
    );
    assert_eq!((repeat.fixed_region_bytes, repeat.region_bytes), (896, 512));
    let alias = &stats[15];
    assert_ne!(
        alias.starts[0], alias.starts[1],
        "borrowed data stays live across call"
    );
    assert_eq!((alias.fixed_region_bytes, alias.region_bytes), (32, 32));

    let solo = &sources[12..13];
    assert!(matches!(
        Program::new(solo, usize::MAX, 1020),
        Err(Error::MemoryBudget)
    ));
    assert!(Allocated::new(solo, seq.stack + 16, 1020).is_ok());
    assert!(matches!(
        Allocated::new(solo, seq.stack + 15, 1020),
        Err(AllocationError::Stack)
    ));
    assert!(matches!(
        Allocated::new(solo, seq.stack + 16, 1019),
        Err(AllocationError::MemoryBudget)
    ));
    let pair = stack_pair(0);
    let nested = &stats[17];
    assert_eq!((nested.region_bytes, nested.memory), (80, 176));
    assert!(Allocated::new(&pair, nested.stack + 16, 176).is_ok());
    assert!(matches!(
        Allocated::new(&pair, nested.stack + 16, 175),
        Err(AllocationError::MemoryBudget)
    ));
    assert!(matches!(
        Allocated::new(&pair, nested.stack + 15, 176),
        Err(AllocationError::Stack)
    ));
    for id in [4, 12, 13, 14, 15, 17] {
        let s = &stats[id];
        println!("B016H4D_LAYOUT id={id} region_bytes={}->{} frame_bytes={}->{} stack_bytes={}->{} aggregate_region_bytes={}->{} offsets={:?}",
                 s.fixed_region_bytes, s.region_bytes, s.fixed_frame, s.frame, s.fixed_stack + 16,
                 s.stack + 16, s.fixed_memory, s.memory, s.starts);
    }
    println!("B016H4D_CERTIFICATES: PASS");
}
