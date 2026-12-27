mod emit;
#[path = "../b016h4c2_flow/ir.rs"]
pub mod ir;
#[path = "../b016h4d_flow/layout.rs"]
mod layout;
#[path = "../b016h4d_flow/lifetime.rs"]
mod lifetime;
#[path = "../b016h4c2_flow/memory.rs"]
mod memory;
#[path = "../b016h4c2_flow/plan.rs"]
mod plan;

mod validate {
    include!("../b016h4c2_flow/validate.rs");

    pub(super) fn checked_fixed<'a>(
        sources: &'a [ir::Function],
    ) -> Result<Vec<plan::Function<'a>>, Error> {
        Ok(Program::new(sources, usize::MAX, usize::MAX)?.0)
    }
}

mod lower {
    include!("../b016h4d_flow/lower.rs");

    impl Allocated<'_> {
        pub(crate) fn optimized_assembly(&self, sources: &[ir::Function]) -> String {
            super::emit::optimized(&self.functions, sources)
        }
    }
}

pub use ir::*;
pub use lower::Allocated;
