#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
export LC_ALL=C
[[ $(uname -sm) == "Linux x86_64" ]]
work_dir=$(mktemp -d)
trap 'rm -rf -- "$work_dir"' EXIT

historical=(MANIFEST.sha256)
for n in $(seq -w 002 015); do historical+=("evidence/B${n}_MANIFEST.sha256"); done
for n in B C D E E2 E3 F1 F2 F2R F3 G G2 H1 H2 H3A H3B H3B2 I1 I2 I3 I3B I4 I5; do
    historical+=("evidence/B015${n}_MANIFEST.sha256")
done
for n in A B C D E F G H1 H2 H3 H4A H4B; do
    historical+=("evidence/B016${n}_MANIFEST.sha256")
done
manifests=("${historical[@]}" evidence/B016H4C1_MANIFEST.sha256)
check_manifests() {
    for manifest in "${manifests[@]}"; do
        sha256sum --check --strict --quiet "$manifest"
    done
}
sha256sum "${manifests[@]}" > "$work_dir/manifests.sha256"
check_manifests
printf 'B016H4C1_MANIFESTS: PASS historical=%s candidate=1\n' "${#historical[@]}"

cp -a -- engine backends "$work_dir/"
export RUSTFLAGS=-Dunsafe-code CARGO_TARGET_DIR="$work_dir/target"
for mode in debug release; do
    flags=()
    if [[ $mode == release ]]; then flags=(--release); fi
    asm="$work_dir/$mode.S"
    exe="$work_dir/$mode.elf"
    timeout 60 cargo run --locked --offline "${flags[@]}" \
        --manifest-path "$work_dir/backends/cpu/Cargo.toml" \
        --example b016h4c1 -- "$asm" | tee "$work_dir/$mode.log"

    awk '
        /\.section[[:space:]]+\.note\.GNU-stack/ { count++; section = NR }
        END { exit !(count == 1 && section == NR) }
    ' "$asm"
    gcc -std=c11 -O2 -Wall -Wextra -Werror -Wa,--fatal-warnings \
        tests/b016h4c1_native.c tests/b016h4c1_bridge.S "$asm" -o "$exe"
    timeout 10 "$exe" | tee -a "$work_dir/$mode.log"
    readelf -W -l "$exe" > "$work_dir/$mode.segments"
    awk '
        $1 == "LOAD" || $1 == "GNU_STACK" {
            flags = ""
            for (i = 7; i < NF; ++i) flags = flags $i
            if ($1 == "LOAD") {
                ++loads
                if (flags ~ /W/ && flags ~ /E/) bad = 1
            } else {
                ++stacks
                if (flags != "RW") bad = 1
            }
        }
        END { exit !(loads && stacks == 1 && !bad) }
    ' "$work_dir/$mode.segments"
    printf 'B016H4C1_ELF: PASS mode=%s GNU_STACK=RW W+E_LOAD=0\n' "$mode"
done
cmp "$work_dir/debug.S" "$work_dir/release.S"
cmp "$work_dir/debug.log" "$work_dir/release.log"
sha256sum --check --strict --quiet "$work_dir/manifests.sha256"
check_manifests
echo 'B016H4C1: PASS'
