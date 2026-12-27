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
manifest="$work/backends/cpu/Cargo.toml"

for mode in debug release; do
    flags=()
    if [[ $mode == release ]]; then flags=(--release); fi
    timeout 60 cargo test --offline --locked "${flags[@]}" --manifest-path "$manifest" --example b016h4d
    timeout 60 cargo run --offline --locked "${flags[@]}" --manifest-path "$manifest" \
        --example b016h4d -- "$work/$mode-fixed.S" "$work/$mode-reused.S" | tee "$work/$mode.layout"
    for layout in fixed reused; do
        src="$work/$mode-$layout"
        awk '
            /\.section[[:space:]]+\.note\.GNU-stack/ { count++; section=NR }
            END { exit !(count == 1 && section == NR) }
        ' "$src.S"
        cat "$src.S" tests/b016h4c2_probe.S > "$src-test.S"
        for corpus in b016h4c2 b016h4d; do
            exe="$src-$corpus.elf"
            gcc -std=c11 -O2 -Wall -Wextra -Werror -Wa,--fatal-warnings \
                "tests/${corpus}_native.c" tests/b016h4c1_bridge.S "$src-test.S" -o "$exe"
            timeout 10 "$exe" | tee -a "$src.log"
            readelf -W -l "$exe" > "$src.segments"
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
            ' "$src.segments"
            printf 'B016H4D_ELF: PASS mode=%s layout=%s corpus=%s GNU_STACK=RW W+E_LOAD=0\n' "$mode" "$layout" "$corpus"
        done
    done
    cmp "$work/$mode-fixed.log" "$work/$mode-reused.log"
done
for layout in fixed reused; do
    cmp "$work/debug-$layout.S" "$work/release-$layout.S"
    cmp "$work/debug-$layout.log" "$work/release-$layout.log"
done
cmp "$work/debug.layout" "$work/release.layout"
sha256sum --check --strict --quiet "$work/manifests.sha256"
bash tests/verify.sh
echo 'B016H4D: PASS'
