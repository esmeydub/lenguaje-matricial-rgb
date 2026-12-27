#![forbid(unsafe_code)]
#[allow(dead_code)]
mod b016h1_ir;
mod b016h4c2_cases;
mod b016h4c2_flow;

use b016h4c2_flow::Program;

fn main() {
    b016h4c2_cases::negative::check();
    let sources = b016h4c2_cases::functions();
    let program = Program::new(&sources, 65536, 8192).expect("valid C2 programs");
    let [_, output] = std::env::args_os()
        .collect::<Vec<_>>()
        .try_into()
        .expect("usage: b016h4c2 OUTPUT.S");
    std::fs::write(output, program.assembly()).unwrap();
    println!("B016H4C2_EMISSION: PASS functions={}", sources.len());
}
