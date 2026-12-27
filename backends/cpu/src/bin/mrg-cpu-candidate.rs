//! Private ELF candidate generator. The CPU driver audits before publication.
#![forbid(unsafe_code)]

#[allow(dead_code)]
#[path = "../../examples/b016h1_ir/mod.rs"]
mod b016h1_ir;
#[allow(dead_code, unused_imports)]
#[path = "../../examples/b016h4e_format/mod.rs"]
mod b016h4e_format;
#[allow(dead_code, unused_imports)]
#[path = "../../examples/b016h5_loop_impl/mod.rs"]
mod b016h5_loop_impl;
#[path = "../../examples/b016h5_loop_impl/compile.rs"]
mod compile;

use b016h5_loop_impl as b016h4d_flow;
use std::{env, path::Path, process::ExitCode};

fn main() -> ExitCode {
    let args: Vec<_> = env::args_os().skip(1).collect();
    let result = match args.as_slice() {
        [source, output] => compile::run(Path::new(source), Path::new(output)),
        _ => Err("usage: mrg-cpu-candidate SOURCE.mrg CANDIDATE.elf".into()),
    };
    match result {
        Ok(()) => ExitCode::SUCCESS,
        Err(error) => {
            eprintln!("{error}");
            ExitCode::FAILURE
        }
    }
}
