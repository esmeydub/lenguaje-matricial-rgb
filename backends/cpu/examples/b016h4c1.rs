#![forbid(unsafe_code)]
mod b016h1_ir;
mod b016h4c1_cases;
mod b016h4c1_flow;

use b016h4c1_flow::Program;

fn main() {
    b016h4c1_cases::check_rejections();
    let functions = b016h4c1_cases::functions();
    let program = Program::new(&functions, 65_536).unwrap();
    let [_, output] = std::env::args_os()
        .collect::<Vec<_>>()
        .try_into()
        .expect("usage: b016h4c1 OUTPUT.S");
    std::fs::write(output, program.assembly()).unwrap();
    println!("B016H4C1_EMISSION: PASS functions={}", functions.len());
}
