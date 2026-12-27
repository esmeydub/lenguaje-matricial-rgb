#![forbid(unsafe_code)]
#[allow(dead_code)]
mod b016h1_ir;
mod b016h4c2_cases;
mod b016h4d_cases;
mod b016h4d_flow;

// The original corpus imports its IR and fixed-layout validator by this name.
use b016h4d_flow as b016h4c2_flow;
use b016h4d_flow::{Allocated, Program};

fn main() {
    b016h4c2_cases::negative::check();
    let mut source = b016h4c2_cases::functions();
    source.extend(b016h4d_cases::functions());
    let fixed = Program::new(&source, 65536, 8192).expect("fixed-layout control");
    let reused = Allocated::new(&source, 65536, 8192).expect("verified memory layout");
    b016h4d_cases::check(&source, &reused);
    let [_, fixed_path, reused_path] = std::env::args_os()
        .collect::<Vec<_>>()
        .try_into()
        .expect("usage: b016h4d FIXED.S REUSED.S");
    std::fs::write(fixed_path, fixed.assembly()).unwrap();
    std::fs::write(reused_path, reused.assembly()).unwrap();
}
