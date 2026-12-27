#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
export LC_ALL=C
[[ $(uname -sm) == "Linux x86_64" ]]
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT

bash tests/verify.sh
sha256sum MANIFEST.sha256 evidence/*_MANIFEST.sha256 > "$work/manifests.sha256"
cp -a -- engine backends "$work/"
export RUSTFLAGS=-Dunsafe-code CARGO_TARGET_DIR="$work/target"

for mode in debug release; do
    flags=()
    if [[ $mode == release ]]; then flags=(--release); fi
    asm="$work/$mode.S"
    elf="$work/$mode.elf"
    timeout 60 cargo run --offline --locked "${flags[@]}" \
        --manifest-path "$work/backends/cpu/Cargo.toml" --example b016h4c2 -- "$asm" \
        | tee "$work/$mode.log"
    awk '
        /\.section[[:space:]]+\.note\.GNU-stack/ { count++; section=NR }
        END { exit !(count == 1 && section == NR) }
    ' "$asm"
    cat "$asm" tests/b016h4c2_probe.S > "$work/$mode-test.S"
    gcc -std=c11 -O2 -Wall -Wextra -Werror -Wa,--fatal-warnings \
        tests/b016h4c2_native.c tests/b016h4c1_bridge.S "$work/$mode-test.S" -o "$elf"
    timeout 10 "$elf" | tee -a "$work/$mode.log"
    readelf -W -l "$elf" > "$work/$mode.segments"
    awk '
        $1 == "LOAD" || $1 == "GNU_STACK" {
            flags=""
            for (i=7; i<NF; ++i) flags=flags $i
            if ($1 == "LOAD") {
                ++loads
                if (flags ~ /W/ && flags ~ /E/) bad=1
            } else {
                ++stacks
                if (flags != "RW") bad=1
            }
        }
        END { exit !(loads && stacks == 1 && !bad) }
    ' "$work/$mode.segments"
    printf 'B016H4C2_ELF: PASS mode=%s GNU_STACK=RW W+E_LOAD=0\n' "$mode"
done
cmp "$work/debug.S" "$work/release.S"
cmp "$work/debug.log" "$work/release.log"
sha256sum --check --strict --quiet "$work/manifests.sha256"
bash tests/verify.sh
echo 'B016H4C2: PASS'
