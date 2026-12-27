use super::*;
use crate::b016h4c2_flow::{Error, Program};

pub fn check() {
    let mut rejected = 0;
    let mut expect = |functions: Vec<Function>, stack, memory, error| {
        assert_eq!(Program::new(&functions, stack, memory).err(), Some(error));
        rejected += 1;
    };
    let test = |steps, error| (vec![root(steps, 0)], 65536, 8192, error);
    let cases = [
        test(vec![create(O)], Error::Escape),
        test(
            vec![create(O), borrow(O, L, Read), borrow(O, R, Write)],
            Error::Permission,
        ),
        test(
            vec![create(O), borrow(O, L, Write), borrow(O, R, Read)],
            Error::Permission,
        ),
        test(
            vec![
                create(O),
                borrow(O, L, Read),
                mem(Store {
                    loan: L,
                    index: 0,
                    value: 0,
                }),
            ],
            Error::Permission,
        ),
        test(
            vec![create(O), borrow(O, L, Read), mem(Drop(O))],
            Error::Permission,
        ),
        test(
            vec![
                create(O),
                borrow(O, L, Read),
                mem(Move { from: O, to: MOVED }),
            ],
            Error::Permission,
        ),
        test(vec![create(O), mem(Drop(O)), mem(Drop(O))], Error::Lifetime),
        test(
            vec![create(O), mem(Move { from: O, to: MOVED }), mem(Drop(O))],
            Error::Generation,
        ),
        test(
            vec![
                create(O),
                borrow(O, L, Read),
                mem(End(L)),
                borrow(O, BRANCH_L, Read),
                mem(Load { loan: L, index: 0 }),
            ],
            Error::Generation,
        ),
        test(vec![create(O), mem(Drop(O)), create(O)], Error::Generation),
        test(vec![create(IMPORT)], Error::Generation),
        test(vec![create(O), create(MOVED)], Error::Lifetime),
        test(
            vec![mem(Create {
                owner: O,
                len: 0,
                init: 0,
            })],
            Error::Interface,
        ),
        test(
            vec![create(O), borrow(O, L, Read), mem(End(L)), mem(End(L))],
            Error::Lifetime,
        ),
        test(
            vec![
                create(O),
                borrow(O, L, Read),
                mem(Load { loan: L, index: 2 }),
            ],
            Error::Reference,
        ),
        test(
            vec![
                expr(&[0, 1], &[(Bool, Eq(0, 1))], Bool),
                create(O),
                borrow(O, L, Read),
                mem(Load { loan: L, index: 2 }),
            ],
            Error::Type,
        ),
        test(
            vec![
                create(O),
                expr(&[0, 1], &[(Bool, Eq(0, 1))], Bool),
                Step::If {
                    condition: 2,
                    yes: arm(&[0, 1], vec![mem(Drop(O))], 0),
                    no: arm(&[0, 1], vec![], 0),
                },
            ],
            Error::Join,
        ),
        test(
            vec![
                create(O),
                Step::Repeat {
                    count: 0,
                    initial: 0,
                    captures: arm(&[1], vec![borrow(O, L, Read)], 0),
                },
            ],
            Error::Backedge,
        ),
        test(
            vec![Step::Repeat {
                count: 4097,
                initial: 0,
                captures: arm(&[1], vec![], 0),
            }],
            Error::Limit,
        ),
        test(vec![call(0, [0, 1], Transfer::None)], Error::CallOrder),
        test(vec![call(1, [0, 1], Transfer::None)], Error::Target),
    ];
    for (functions, stack, memory, error) in cases {
        expect(functions, stack, memory, error);
    }

    expect(
        vec![function(
            1,
            false,
            Interface::Loan(Read, 4),
            vec![mem(End(IMPORT))],
            0,
        )],
        65536,
        8192,
        Error::Permission,
    );
    expect(
        vec![function(
            1,
            true,
            Interface::Take(4),
            vec![mem(Drop(IMPORT))],
            0,
        )],
        65536,
        8192,
        Error::Interface,
    );
    expect(
        vec![function(1, false, Interface::Take(4), vec![], 0)],
        65536,
        8192,
        Error::Escape,
    );
    let caller = |steps| {
        vec![
            function(1, false, Interface::Take(4), vec![mem(Drop(IMPORT))], 0),
            root(steps, 0),
        ]
    };
    expect(
        caller(vec![
            create(O),
            borrow(O, L, Read),
            call(0, [0, 1], Transfer::Take(O)),
        ]),
        65536,
        8192,
        Error::Permission,
    );
    expect(
        caller(vec![
            create(O),
            borrow(O, L, Read),
            call(0, [0, 1], Transfer::Loan(L)),
        ]),
        65536,
        8192,
        Error::Interface,
    );
    expect(
        caller(vec![
            create(O),
            call(0, [0, 1], Transfer::Take(O)),
            mem(Drop(O)),
        ]),
        65536,
        8192,
        Error::Lifetime,
    );
    expect(
        caller(vec![
            mem(Create {
                owner: O,
                len: 3,
                init: 0,
            }),
            call(0, [0, 1], Transfer::Take(O)),
        ]),
        65536,
        8192,
        Error::Interface,
    );
    expect(
        vec![
            function(2, false, Interface::Scalar, vec![], 0),
            root(vec![call(0, [0, 1], Transfer::None)], 0),
        ],
        65536,
        8192,
        Error::Visibility,
    );
    expect(
        vec![root(vec![create(O), mem(Drop(O))], 0)],
        65536,
        15,
        Error::MemoryBudget,
    );
    expect(
        vec![root(vec![create(O), mem(Drop(O))], 0)],
        79,
        16,
        Error::Stack,
    );
    assert!(Program::new(&[root(vec![create(O), mem(Drop(O))], 0)], 80, 16).is_ok());
    expect(
        vec![root(vec![create(O), borrow(O, L, Read)], 0)],
        65536,
        8192,
        Error::Escape,
    );
    expect(
        vec![
            function(1, false, Interface::Loan(Write, 4), vec![], 0),
            root(
                vec![
                    create(O),
                    borrow(O, L, Read),
                    call(0, [0, 1], Transfer::Loan(L)),
                ],
                0,
            ),
        ],
        65536,
        8192,
        Error::Interface,
    );
    let overlapping_frames = || {
        vec![
            function(
                1,
                false,
                Interface::Scalar,
                vec![create(O), mem(Drop(O))],
                0,
            ),
            root(
                vec![create(O), call(0, [0, 1], Transfer::None), mem(Drop(O))],
                2,
            ),
        ]
    };
    expect(overlapping_frames(), 65536, 31, Error::MemoryBudget);
    assert!(Program::new(&overlapping_frames(), 65536, 32).is_ok());
    println!("B016H4C2_VALIDATION: PASS rejected={rejected}");
}
