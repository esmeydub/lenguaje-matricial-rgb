use crate::{
    b016h4e_format::{decode, MAX_FILE},
    b016h5_loop_impl::Allocated,
};
use std::{
    fs::{self, File, OpenOptions},
    io::{Read, Write},
    os::unix::fs::{DirBuilderExt, OpenOptionsExt},
    path::{Path, PathBuf},
    process::Command,
    time::{SystemTime, UNIX_EPOCH},
};

struct Scratch(PathBuf);

impl Scratch {
    fn new() -> std::io::Result<Self> {
        let stamp = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .map_err(std::io::Error::other)?;
        let path = std::env::temp_dir().join(format!(
            "mrg-h5-loop-{}-{}",
            std::process::id(),
            stamp.as_nanos()
        ));
        fs::DirBuilder::new().mode(0o700).create(&path)?;
        Ok(Self(path))
    }

    fn command(&self, utility: &str, args: &[&str]) -> Result<(), String> {
        let result = Command::new(utility)
            .args(args)
            .current_dir(&self.0)
            .output()
            .map_err(|error| format!("{utility}: {error}"))?;
        if !result.status.success() {
            return Err(format!(
                "{utility}: {}",
                String::from_utf8_lossy(&result.stderr)
            ));
        }
        Ok(())
    }
}

impl Drop for Scratch {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.0);
    }
}

pub(super) fn run(input: &Path, output: &Path) -> Result<(), String> {
    let file = File::open(input).map_err(|e| e.to_string())?;
    if !file.metadata().map_err(|e| e.to_string())?.is_file() {
        return Err("expected a regular source file".into());
    }
    let mut bytes = Vec::new();
    file.take((MAX_FILE + 1) as u64)
        .read_to_end(&mut bytes)
        .map_err(|e| e.to_string())?;
    let image = decode(&bytes).map_err(|e| format!("MRGE: {e:?}"))?;
    let plan = Allocated::new(&image.functions, 65536, 8192).map_err(|e| format!("IR: {e:?}"))?;
    let scratch = Scratch::new().map_err(|e| e.to_string())?;
    let start =
        include_str!("../b016h4e_format/start.S").replace("ENTRY", &image.entry.to_string());
    fs::write(
        scratch.0.join("program.S"),
        start + &plan.optimized_assembly(&image.functions),
    )
    .map_err(|e| e.to_string())?;
    fs::write(
        scratch.0.join("elf.ld"),
        include_bytes!("../b016h4e_format/elf.ld"),
    )
    .map_err(|e| e.to_string())?;
    scratch.command(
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
    scratch.command(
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
    let elf = fs::read(scratch.0.join("program.elf")).map_err(|e| e.to_string())?;
    OpenOptions::new()
        .write(true)
        .create_new(true)
        .mode(0o600)
        .open(output)
        .and_then(|mut file| file.write_all(&elf))
        .map_err(|e| e.to_string())
}
