// Use the stable emitter for every instruction outside the matched repeat.
include!("../b016h4c2_flow/emit.rs");

use super::ir::{self, Memory, Mode, Step};

pub(super) fn optimized(functions: &[Function<'_>], sources: &[ir::Function]) -> String {
    let mut text = assembly(functions);
    for (id, (function, source)) in functions.iter().zip(sources).enumerate() {
        optimize_block(&mut text, id, &function.body, &source.body);
    }
    text
}

fn invariant_index(body: &ir::Block) -> Option<usize> {
    let [Step::Memory(Memory::Borrow {
        loan,
        mode: Mode::Read,
        ..
    }), Step::Memory(Memory::Load { loan: read, index }), Step::Memory(Memory::End(end))] =
        body.steps.as_slice()
    else {
        return None;
    };
    if loan == read
        && loan == end
        && body.output == body.params.len()
        && (1..body.params.len()).contains(index)
    {
        return Some(index - 1);
    }
    None
}

fn optimize_block(text: &mut String, id: usize, block: &Block<'_>, source: &ir::Block) {
    assert_eq!(block.steps.len(), source.steps.len());
    for (step, source) in block.steps.iter().zip(&source.steps) {
        match (step, source) {
            (
                Instruction::If { yes, no, .. },
                Step::If {
                    yes: left,
                    no: right,
                    ..
                },
            ) => {
                optimize_block(text, id, &yes.body, &left.body);
                optimize_block(text, id, &no.body, &right.body);
            }
            (
                Instruction::Repeat {
                    count,
                    captures,
                    result,
                    ..
                },
                Step::Repeat {
                    captures: source, ..
                },
            ) => {
                let Some(captured) = invariant_index(&source.body).filter(|_| *count > 1) else {
                    optimize_block(text, id, &captures.body, &source.body);
                    continue;
                };
                let [Instruction::Ownership, Instruction::Load {
                    region,
                    index,
                    result: loaded,
                }, Instruction::Ownership] = captures.body.steps.as_slice()
                else {
                    unreachable!("allocated read-only repeat");
                };
                assert_eq!(index.word, captures.body.params[captured + 1].word);
                assert_eq!(loaded.word, captures.body.result.word);
                let original = &mut Emitter {
                    text: String::new(),
                    id,
                };
                original.step(step);
                let mut optimized = Emitter {
                    text: String::new(),
                    id,
                };
                let label = result.word;
                optimized.line(format_args!(".L{id}_{label}_loop:"));
                // Iteration, borrow and load are due before checking the index.
                optimized.charge(3);
                optimized.indexed_address(*region, captures.args[captured]);
                optimized.line(format_args!(" mov (%rdi,%rcx,4),%eax"));
                // End the first loan and pay for every omitted iteration.
                optimized.charge(1 + 4 * (count - 1));
                optimized.store(*result);
                optimized.line(format_args!(".L{id}_{label}_exit:"));
                let start = text.find(&original.text).expect("stable repeat emission");
                text.replace_range(start..start + original.text.len(), &optimized.text);
            }
            _ => {}
        }
    }
}

impl Emitter {
    fn charge(&mut self, amount: u32) {
        let id = self.id;
        self.line(format_args!(
            " mov 0(%rsp),%r11\n cmpl ${amount},(%r11)\n jb .L{id}_fuel\n subl ${amount},(%r11)"
        ));
    }
}
