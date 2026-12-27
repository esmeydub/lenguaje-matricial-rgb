use super::fixtures::{arm, binary, block, call, expr, functions, loop_with, root};
use crate::b016h1_ir::{
    Op::{Add, Eq, Lt},
    Type::{Bool, U24},
};
use crate::b016h4c1_flow::{Error, Function, Program, Step};

pub(crate) fn check_rejections() {
    let mut rejected = 0;
    let mut check = |program: &[Function], budget, expected| {
        assert_eq!(Program::new(program, budget).err(), Some(expected));
        rejected += 1;
    };
    let budget = 65_536;
    check(&[loop_with(4097, vec![], 0)], budget, Error::Limit);
    check(&[root(vec![call(1, 0, 1)], 2)], budget, Error::Target);
    check(&[root(vec![call(0, 0, 1)], 2)], budget, Error::CallOrder);
    check(
        &[root(vec![call(1, 0, 1)], 2), root(vec![call(0, 0, 1)], 2)],
        budget,
        Error::CallOrder,
    );
    check(&[root(vec![], 2)], budget, Error::Reference);
    check(
        &[root(vec![expr(&[2, 0], &[(U24, Add(0, 1))], U24)], 2)],
        budget,
        Error::Reference,
    );
    check(
        &[root(
            vec![Step::If {
                condition: 0,
                yes: arm(&[0], &[U24], vec![], 0),
                no: arm(&[1], &[U24], vec![], 0),
            }],
            2,
        )],
        budget,
        Error::Type,
    );

    let branch = |no| {
        root(
            vec![
                expr(&[0, 1], &[(Bool, Lt(0, 1))], Bool),
                Step::If {
                    condition: 2,
                    yes: arm(&[0], &[U24], vec![], 0),
                    no,
                },
            ],
            3,
        )
    };
    check(
        &[branch(arm(&[2], &[Bool], vec![], 0))],
        budget,
        Error::Type,
    );
    check(
        &[branch(arm(&[0], &[Bool], vec![], 0))],
        budget,
        Error::Type,
    );
    check(&[branch(arm(&[0], &[], vec![], 0))], budget, Error::Type);
    check(
        &[branch(arm(&[1], &[U24], vec![], 1))],
        budget,
        Error::Reference,
    );
    // The then arm has a value at local index zero; the else arm cannot read it.
    check(
        &[branch(arm(&[], &[], vec![], 0))],
        budget,
        Error::Reference,
    );
    check(
        &[branch(arm(&[3], &[U24], vec![], 0))],
        budget,
        Error::Reference,
    );
    check(&[loop_with(0, vec![], 2)], budget, Error::Reference);
    check(
        &[loop_with(
            1,
            vec![expr(&[0, 1], &[(Bool, Lt(0, 1))], Bool)],
            2,
        )],
        budget,
        Error::Type,
    );

    let mut cases = functions();
    cases[3].module = 3;
    cases[0].module = 3;
    check(&cases, budget, Error::Visibility);
    let cases = functions();
    check(&cases, 1, Error::Stack);
    check(&[binary(Add(0, 1))], 63, Error::Stack);
    assert!(Program::new(&[binary(Add(0, 1))], 64).is_ok());

    let bad_signature = Function {
        module: 1,
        public: true,
        body: block(&[U24], vec![], 0),
    };
    check(&[bad_signature], budget, Error::Type);
    check(
        &[
            root(vec![], 0),
            root(
                vec![expr(&[0, 1], &[(Bool, Eq(0, 1))], Bool), call(0, 2, 1)],
                3,
            ),
        ],
        budget,
        Error::Type,
    );
    check(
        &[
            root((0..65).map(|_| call(0, 0, 1)).collect(), 66),
            root(vec![], 0),
        ],
        budget,
        Error::CallOrder,
    );
    check(
        &[
            root(vec![], 0),
            root((0..65).map(|_| call(0, 0, 1)).collect(), 66),
        ],
        budget,
        Error::Limit,
    );
    let chain = |depth| {
        let mut functions = vec![root(vec![], 0)];
        functions.extend((1..depth).map(|id| root(vec![call(id - 1, 0, 1)], 2)));
        functions
    };
    let chain16 = chain(16);
    assert!(Program::new(&chain16, budget).is_ok());
    check(&chain(17), budget, Error::Limit);
    println!("B016H4C1_VALIDATION: PASS rejected={rejected}");
}
