#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
check(){ sha256sum -c MANIFEST.sha256; for n in $(seq -w 002 013); do sha256sum -c "evidence/B${n}_MANIFEST.sha256"; done; }
check
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
cp -a engine backends "$D/"
export RUSTFLAGS=-Dunsafe-code CARGO_TARGET_DIR="$D/target"
M="$D/backends/elf/Cargo.toml"
cargo run --locked --offline --manifest-path "$M" --example b013 -- "$D"
for n in sample wide zero; do cp "$D/$n" "$D/$n.debug"; done
cargo run --locked --offline --release --manifest-path "$M" --example b013 -- "$D"
for n in sample wide zero; do
 cmp "$D/$n" "$D/$n.debug"
 LC_ALL=C readelf -h -l "$D/$n"
 chmod 700 "$D/$n"
 timeout 5 "$D/$n" > "$D/$n.actual"
 cmp "$D/$n.actual" "$D/$n.expected"
 echo "B013_EXECUTION: $n PASS"
 od -An -tu1 "$D/$n.actual"
done
check
echo 'B013_ELF: PASS'
