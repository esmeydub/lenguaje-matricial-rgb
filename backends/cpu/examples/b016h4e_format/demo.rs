use crate::b016h1_ir::{Function as Expr, Node, Op, Type};
use crate::b016h4d_flow::{Block, Function, Handle, Interface, Memory, Mode, Step, Transfer};
use Type::{Bool, U24};

fn expression(args: &[usize], expression: &[(Type, Op)], ret: Type) -> Step {
    let params = vec![U24; args.len()];
    let mut nodes: Vec<_> = (0..args.len())
        .map(|i| Node {
            ty: U24,
            op: Op::Input(i as u8),
        })
        .collect();
    nodes.extend(expression.iter().map(|&(ty, op)| Node { ty, op }));
    Step::Expr {
        args: args.to_vec(),
        body: Expr::new(&params, &nodes, nodes.len() - 1, ret).unwrap(),
    }
}

fn fun(public: bool, steps: Vec<Step>, output: usize) -> Function {
    Function {
        module: 1,
        public,
        memory: Interface::Scalar,
        body: Block {
            params: vec![U24, U24],
            steps,
            output,
        },
    }
}

pub fn arithmetic(subtract: bool) -> Vec<Function> {
    let op = if subtract {
        Op::Sub(0, 1)
    } else {
        Op::Add(0, 1)
    };
    vec![fun(true, vec![expression(&[0, 1], &[(U24, op)], U24)], 2)]
}

/// (units, capacity) -> packing boxes, including one reserve per started group of ten.
pub fn dispatch() -> Vec<Function> {
    use Op::{Add, Const, Div, Eq, Mul, Select, Sub};
    // ceil(n / k) via quotient and remainder. The remainder test avoids
    // overflow in the common shortcut (n + k - 1) / k.
    let ceil = fun(
        false,
        vec![expression(
            &[0, 1],
            &[
                (U24, Div(0, 1)),
                (U24, Mul(2, 1)),
                (U24, Sub(0, 3)),
                (U24, Const(0)),
                (U24, Const(1)),
                (Bool, Eq(4, 5)),
                (U24, Select(7, 5, 6)),
                (U24, Add(2, 8)),
            ],
            U24,
        )],
        2,
    );
    let owner = Handle(0, 1);
    let loan = Handle(0, 1);
    let entry = fun(
        true,
        vec![
            Step::Call {
                target: 0,
                args: [0, 1],
                transfer: Transfer::None,
            }, // value 2: regular boxes
            Step::Memory(Memory::Create {
                owner,
                len: 1,
                init: 2,
            }),
            Step::Memory(Memory::Borrow {
                owner,
                loan,
                mode: Mode::Read,
            }),
            expression(&[], &[(U24, Const(0))], U24), // value 3: index
            Step::Memory(Memory::Load { loan, index: 3 }), // value 4: boxes from the region
            Step::Memory(Memory::End(loan)),
            Step::Memory(Memory::Drop(owner)),
            expression(&[], &[(U24, Const(10))], U24), // value 5: group size
            Step::Call {
                target: 0,
                args: [4, 5],
                transfer: Transfer::None,
            }, // value 6: reserve
            expression(&[4, 6], &[(U24, Add(0, 1))], U24),
        ],
        7,
    );
    vec![ceil, entry]
}
