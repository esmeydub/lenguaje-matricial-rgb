#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cp -a engine backends "$work/"
cd "$work"

CARGO_TARGET_DIR="$work/target" RUSTFLAGS=-Dunsafe-code cargo clippy --offline --locked \
    --manifest-path backends/cpu/Cargo.toml --bin mrg-cpu-candidate
c_sources=(backends/gpu/{device,transfer,runner}.c backends/gpu/{reduction,matmul}/{job,runner}.c)
clang --analyze -std=c11 -Xanalyzer -analyzer-output=text -Wall -Wextra \
    "${c_sources[@]}" > clang-original.log 2>&1
printf 'F17_CLANG_ORIGINAL\n'
grep 'warning:' clang-original.log || true
# Teaching the analyzer that the stable helper exits is only an analysis
# experiment in the disposable checkout.
sed -i 's/^void fatal(/_Noreturn void fatal(/' backends/gpu/runtime.h
clang --analyze -std=c11 -Xanalyzer -analyzer-output=text -Wall -Wextra \
    "${c_sources[@]}" > clang-annotated.log 2>&1
printf 'F17_CLANG_ANNOTATED\n'
grep 'warning:' clang-annotated.log || true
