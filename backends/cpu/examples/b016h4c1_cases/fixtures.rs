use crate::b016h1_ir::{Function as Expr, Node, Op, Type};
use crate::b016h4c1_flow::{Arm, Block, Function, Step};
use Op::{Add, Const, Div, Eq, Input, Lt, Mul, Select, Sub};
use Type::{Bool, U24};

pub(super) fn block(params: &[Type], steps: Vec<Step>, output: usize) -> Block {
    Block {
        params: params.to_vec(),
        steps,
        output,
    }
}

pub(super) fn root(steps: Vec<Step>, output: usize) -> Function {
    Function {
        module: 1,
        public: true,
        body: block(&[U24, U24], steps, output),
    }
}

pub(super) fn expr(args: &[usize], ops: &[(Type, Op)], ret: Type) -> Step {
    let params = vec![U24; args.len()];
    let mut nodes: Vec<_> = (0..args.len())
        .map(|i| Node {
            ty: U24,
            op: Input(i as u8),
        })
        .collect();
    nodes.extend(ops.iter().map(|&(ty, op)| Node { ty, op }));
    Step::Expr {
        args: args.to_vec(),
        body: Expr::new(&params, &nodes, nodes.len() - 1, ret).unwrap(),
    }
}

pub(super) fn call(target: usize, a: usize, b: usize) -> Step {
    Step::Call {
        target,
        args: [a, b],
    }
}

pub(super) fn arm(args: &[usize], params: &[Type], steps: Vec<Step>, output: usize) -> Arm {
    Arm {
        args: args.to_vec(),
        body: block(params, steps, output),
    }
}

pub(super) fn binary(op: Op) -> Function {
    root(vec![expr(&[0, 1], &[(U24, op)], U24)], 2)
}

fn lazy(check: Step, target: usize, selected: usize) -> Function {
    root(
        vec![
            check,
            Step::If {
                condition: 2,
                yes: arm(&[selected], &[U24], vec![], 0),
                no: arm(&[0, 1], &[U24, U24], vec![call(target, 0, 1)], 2),
            },
        ],
        3,
    )
}

pub(super) fn loop_with(count: u32, steps: Vec<Step>, output: usize) -> Function {
    root(
        vec![Step::Repeat {
            count,
            initial: 0,
            captures: arm(&[1], &[U24, U24], steps, output),
        }],
        2,
    )
}

pub(crate) fn functions() -> Vec<Function> {
    let mut add = binary(Add(0, 1));
    add.public = false;
    let mut div = binary(Div(0, 1));
    div.module = 2;
    let mut mul = binary(Mul(0, 1));
    mul.module = 2;

    let lazy_div = lazy(expr(&[0], &[(U24, Const(0)), (Bool, Eq(0, 1))], Bool), 1, 1);
    let lazy_mul = lazy(expr(&[0, 1], &[(Bool, Eq(0, 1))], Bool), 2, 0);
    let combined = loop_with(
        2,
        vec![
            expr(&[0, 1], &[(Bool, Lt(0, 1))], Bool),
            Step::If {
                condition: 2,
                yes: arm(&[0, 1], &[U24, U24], vec![call(0, 0, 1)], 2),
                no: arm(&[0, 1], &[U24, U24], vec![call(1, 0, 1)], 2),
            },
        ],
        3,
    );
    let eager = root(
        vec![expr(
            &[0, 1],
            &[
                (U24, Const(0)),
                (Bool, Eq(0, 2)),
                (U24, Div(0, 1)),
                (U24, Select(3, 1, 4)),
            ],
            U24,
        )],
        2,
    );

    vec![
        add,
        div,
        mul,
        lazy_div,
        lazy_mul,
        loop_with(0, vec![call(0, 0, 1)], 2),
        loop_with(1, vec![call(0, 0, 1)], 2),
        loop_with(4096, vec![call(0, 0, 1)], 2),
        combined,
        eager,
        binary(Sub(0, 1)),
        root(vec![], 0),
        root(vec![call(8, 0, 1)], 2),
    ]
}
