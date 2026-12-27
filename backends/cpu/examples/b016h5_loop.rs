#![forbid(unsafe_code)]
#[allow(dead_code)]
mod b016h1_ir;
#[allow(dead_code)]
#[allow(unused_imports)]
mod b016h4e_format;
#[allow(dead_code, unused_imports)]
mod b016h5_loop_impl;

use b016h5_loop_impl as b016h4d_flow;
use std::{env, path::Path};

#[path = "b016h5_loop_impl/compile.rs"]
mod compile;

fn main() {
    let args: Vec<_> = env::args_os().skip(1).collect();
    let result = match args.as_slice() {
        [mode, input, output] if mode == "compile" => {
            compile::run(Path::new(input), Path::new(output))
        }
        _ => Err("usage: b016h5_loop compile INPUT.mrg OUTPUT.elf".into()),
    };
    if let Err(error) = result {
        eprintln!("{error}");
        std::process::exit(1);
    }
}
