#![forbid(unsafe_code)]
#[allow(dead_code)]
mod b016h1_ir;
#[allow(dead_code)]
mod b016h4c2_cases;
#[allow(dead_code, unused_imports)]
mod b016h4d_flow;
mod b016h4e_format;
#[path = "b016h4e_format/demo.rs"]
mod demo;

use b016h4d_flow as b016h4c2_flow;
use b016h4e_format::{decode, encode, MAX_FILE};
use std::{
    fs::{self, File, OpenOptions},
    io::{Read, Write},
    os::unix::fs::{DirBuilderExt, OpenOptionsExt},
    path::{Path, PathBuf},
    process::Command,
    time::{SystemTime, UNIX_EPOCH},
};

struct Directory(PathBuf);

impl Directory {
    fn new() -> std::io::Result<Self> {
        let stamp = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .map_err(std::io::Error::other)?;
        let path = std::env::temp_dir().join(format!(
            "mrg-h4e-{}-{}",
            std::process::id(),
            stamp.as_nanos()
        ));
        fs::DirBuilder::new().mode(0o700).create(&path)?;
        Ok(Self(path))
    }
}

impl Drop for Directory {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.0);
    }
}

fn command(directory: &Path, utility: &str, args: &[&str]) -> Result<(), String> {
    let result = Command::new(utility)
        .args(args)
        .current_dir(directory)
        .output()
        .map_err(|e| format!("{utility}: {e}"))?;
    if !result.status.success() {
        return Err(format!(
            "{utility}: {}",
            String::from_utf8_lossy(&result.stderr)
        ));
    }
    Ok(())
}

fn source(path: &Path) -> Result<Vec<u8>, String> {
    let file = File::open(path).map_err(|e| e.to_string())?;
    if !file.metadata().map_err(|e| e.to_string())?.is_file() {
        return Err("expected a regular source file".into());
    }
    let mut data = Vec::new();
    file.take((MAX_FILE + 1) as u64)
        .read_to_end(&mut data)
        .map_err(|e| e.to_string())?;
    Ok(data)
}

fn write_new(path: &Path, data: &[u8], mode: u32) -> std::io::Result<()> {
    OpenOptions::new()
        .write(true)
        .create_new(true)
        .mode(mode)
        .open(path)?
        .write_all(data)
}

fn compile(input: &Path, output: &Path) -> Result<(), String> {
    let input = source(input)?;
    let image = decode(&input).map_err(|e| format!("MRGE: {e:?}"))?;
    let program = b016h4d_flow::Allocated::new(&image.functions, 65536, 8192)
        .map_err(|e| format!("IR: {e:?}"))?;
    let scratch = Directory::new().map_err(|e| e.to_string())?;
    let start = include_str!("b016h4e_format/start.S").replace("ENTRY", &image.entry.to_string());
    fs::write(scratch.0.join("program.S"), start + &program.assembly())
        .map_err(|e| e.to_string())?;
    fs::write(
        scratch.0.join("elf.ld"),
        include_bytes!("b016h4e_format/elf.ld"),
    )
    .map_err(|e| e.to_string())?;
    command(
        &scratch.0,
        "as",
        &[
            "--64",
            "-L",
            "--fatal-warnings",
            "-o",
            "program.o",
            "program.S",
        ],
    )?;
    command(
        &scratch.0,
        "ld",
        &[
            "--build-id=none",
            "--discard-none",
            "-z",
            "noexecstack",
            "-T",
            "elf.ld",
            "-o",
            "program.elf",
            "program.o",
        ],
    )?;
    let bytes = fs::read(scratch.0.join("program.elf")).map_err(|e| e.to_string())?;
    // The independent checker examines this candidate before it is executed.
    write_new(output, &bytes, 0o600).map_err(|e| e.to_string())?;
    Ok(())
}

fn main() {
    let args: Vec<_> = std::env::args_os().skip(1).collect();
    let result = match args.as_slice() {
        [mode, input, output] if mode == "compile" => compile(Path::new(input), Path::new(output)),
        [mode, output] if mode == "demo" => encode(&demo::dispatch(), 1)
            .map_err(|e| format!("demo: {e:?}"))
            .and_then(|bytes| {
                write_new(Path::new(output), &bytes, 0o600).map_err(|e| e.to_string())
            }),
        [mode, directory] if mode == "fixtures" => {
            let f = b016h4c2_cases::functions();
            let path = Path::new(directory);
            let extra = [
                ("add.mrg", demo::arithmetic(false), 0),
                ("sub.mrg", demo::arithmetic(true), 0),
                ("dispatch.mrg", demo::dispatch(), 1),
            ];
            (0..f.len())
                .filter(|&id| f[id].public)
                .map(|id| (format!("entry-{id}.mrg"), f.as_slice(), id))
                .chain(
                    extra
                        .iter()
                        .map(|(name, functions, id)| (name.to_string(), functions.as_slice(), *id)),
                )
                .try_for_each(|(name, functions, entry)| {
                    let bytes = encode(functions, entry).map_err(|e| format!("fixture: {e:?}"))?;
                    write_new(&path.join(name), &bytes, 0o600).map_err(|e| e.to_string())
                })
        }
        _ => Err(
            "usage: b016h4e compile INPUT.mrg OUTPUT.elf | fixtures DIRECTORY | demo OUTPUT.mrg"
                .into(),
        ),
    };
    if let Err(error) = result {
        eprintln!("{error}");
        std::process::exit(1);
    }
}
