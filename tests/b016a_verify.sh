#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
check(){ sha256sum -c MANIFEST.sha256; for n in $(seq -w 002 015); do sha256sum -c "evidence/B${n}_MANIFEST.sha256"; done; for n in B C D E E2 E3 F1 F2 F2R F3 G G2 H1 H2 H3A H3B H3B2 I1 I2 I3 I3B I4 I5; do sha256sum -c "evidence/B015${n}_MANIFEST.sha256"; done; sha256sum -c evidence/B016A_MANIFEST.sha256; }
check
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
cp -a engine backends "$D/"
export RUSTFLAGS=-Dunsafe-code CARGO_TARGET_DIR="$D/target"
for mode in debug release; do
 flags=(); if [[ $mode == release ]]; then flags=(--release); fi
 cargo build --locked --offline "${flags[@]}" --manifest-path "$D/backends/cpu/Cargo.toml" --example mrg
 cargo test --locked --offline "${flags[@]}" --manifest-path "$D/backends/cpu/Cargo.toml" --example mrg_b016a
 cargo build --locked --offline "${flags[@]}" --manifest-path "$D/backends/cpu/Cargo.toml" --example mrg_b016a
 OLD="$D/target/$mode/examples/mrg"
 M="$D/target/$mode/examples/mrg_b016a"
 python3 - "$D" <<'PY2'
import struct,zlib,sys,pathlib
p=pathlib.Path(sys.argv[1])
for profile, pixels in [(1,bytes([4,0,0,4,1,0,2,0,1,7,2,0])),(2,bytes([0,2,0,4,0,0,4,1,0,2,2,1,7,1,0]))]:
 m=b'LMRGB001'+struct.pack('<QQ',len(pixels)//3,1)+pixels
 b=b'MRG00001'+struct.pack('<7I',profile,7,0,0,len(pixels)//3,1,len(m))+m
 b+=struct.pack('<I',zlib.crc32(b));(p/f'p{profile}.mrg').write_bytes(b)
 (p/f'bad{profile}.mrg').write_bytes(b[:-1])
PY2
 for p in 1 2; do
 "$M" check "$D/p$p.mrg"
 "$M" inspect "$D/p$p.mrg"
 "$M" compile "$D/p$p.mrg" -o "$D/$mode$p.elf"
 "$M" verify "$D/$mode$p.elf"
 "$OLD" compile "$D/p$p.mrg" -o "$D/old$mode$p.elf"
 cmp "$D/old$mode$p.elf" "$D/$mode$p.elf"
 printf '\012\000\000\024\000\000' | "$D/$mode$p.elf" > "$D/result"
 printf '\036\000\000' | cmp - "$D/result"
 if "$M" compile "$D/p$p.mrg" -o "$D/$mode$p.elf"; then exit 1; fi
 if "$M" check "$D/bad$p.mrg"; then exit 1; fi
 done
 cmp "$D/$mode"1.elf "$D/$mode"2.elf
 echo "B016A_CLI: PASS mode=$mode"
done
cmp "$D/debug1.elf" "$D/release1.elf"
check
echo 'B016A: PASS'
