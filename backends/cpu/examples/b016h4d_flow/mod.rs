#[path = "../b016h4c2_flow/emit.rs"]
mod emit;
#[path = "../b016h4c2_flow/ir.rs"]
pub mod ir;
#[path = "../b016h4c2_flow/memory.rs"]
mod memory;
#[path = "../b016h4c2_flow/plan.rs"]
mod plan;

// Reuse the complete stable validator. The adapter gets its typed plan from
// the same module, keeping the stable files and their public API intact.
mod validate {
    include!("../b016h4c2_flow/validate.rs");

    pub(super) fn checked_fixed<'a>(
        sources: &'a [ir::Function],
    ) -> Result<Vec<plan::Function<'a>>, Error> {
        Ok(Program::new(sources, usize::MAX, usize::MAX)?.0)
    }
}

mod layout;
mod lifetime;
mod lower;

pub use ir::*;
pub use lower::{Allocated, AllocationError};
pub use validate::Program;
