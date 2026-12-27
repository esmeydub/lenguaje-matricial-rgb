"""Validate an optimized ELF by translation from an audited H4-E baseline."""
import re

from h4e.elf import instructions, require
from h4e.verify_code import SLOT, audit, exact, number, symbol


def repeats(block):
    for step in block.steps:
        if step[0] == 2:
            for _, arm in step[2:]:
                yield from repeats(arm)
        if step[0] == 3:
            yield step
            yield from repeats(step[3][1])


def captured_index(step):
    _, count, _, (captures, body) = step
    if count < 2 or len(body.steps) != 3:
        return None
    borrow, load, end = body.steps
    if ([borrow[0], load[0], end[0]] == [5, 9, 6] and borrow[3] == 0
            and borrow[2] == load[1] == end[1] and 1 <= load[2] <= len(captures)
            and body.output == len(body.params)):
        return load[2] - 1
    return None


def replacements(image, source, rows):
    at = {row.pc: i for i, row in enumerate(rows)}
    for fid, function in enumerate(source.functions):
        labels = sorted(
            (label for label in image.symbols if re.fullmatch(rf"\.L{fid}_\d+_loop", label)),
            key=lambda label: symbol(image, label),
        )
        for label, step in zip(labels, repeats(function.body), strict=True):
            index = captured_index(step)
            if index is None:
                continue
            _, count, _, (captures, _) = step
            start = at[symbol(image, label)]
            end = at[symbol(image, label.replace("_loop", "_exit"))]
            fuel = symbol(image, f".L{fid}_fuel")
            bounds = symbol(image, f".L{fid}_bounds")
            copy = start + 8 + 2 * index
            load = start + 16 + 2 * len(captures)
            init, counter = rows[start - 2:start]
            require(counter.op == "movl" and counter.args.startswith(f"${count},"),
                    "baseline repeat count")
            result = number(init.args, rf"%eax,{SLOT}", "baseline result slot")
            index_src = number(rows[copy].args, rf"{SLOT},%eax", "baseline capture source")
            index_dst = number(rows[copy + 1].args, rf"%eax,{SLOT}", "baseline capture destination")
            guard = rows[load:load + 5]
            require(end == load + 14, "baseline invariant load span")
            exact(rows[copy:copy + 2], [
                ("mov", f"{index_src}(%rsp),%eax"), ("mov", f"%eax,{index_dst}(%rsp)"),
            ], "baseline capture copy")
            exact([guard[0], guard[2], guard[4], rows[end - 3], rows[end - 1]], [
                ("mov", f"{index_dst}(%rsp),%ecx"), ("jae", str(bounds)),
                ("mov", "(%rdi,%rcx,4),%eax"), ("mov", f"%eax,{result}(%rsp)"),
                ("jmp", str(rows[start].pc)),
            ], "baseline read and repeat destination")
            yield start - 3, end, label, fuel, bounds, count, result, index_src, guard


def audit_pair(baseline, optimized, source):
    audit(baseline, source)
    require(baseline.symbols.keys() == optimized.symbols.keys(), "optimized symbol set")
    before = instructions(baseline)
    after = instructions(optimized)
    require(all(a.pc < b.pc for a, b in zip(after, after[1:])), "optimized instruction order")
    old_at, new_at = 0, 0
    targets = {}
    redirects = {}
    replacements_found = []
    unchanged = []

    def keep(stop):
        nonlocal old_at, new_at
        length = stop - old_at
        require(length >= 0 and new_at + length <= len(after), "unchanged instruction span")
        pairs = list(zip(before[old_at:stop], after[new_at:new_at + length], strict=True))
        targets.update((old.pc, new.pc) for old, new in pairs)
        unchanged.extend(pairs)
        old_at, new_at = stop, new_at + length

    for start, end, label, fuel, bounds, count, result, index, guard in replacements(baseline, source, before):
        keep(start)
        require(new_at + 14 < len(after) and after[new_at].pc == symbol(optimized, label)
                and after[new_at + 14].pc == symbol(optimized, label.replace("_loop", "_exit")),
                "optimized repeat span")
        targets[before[start].pc] = after[new_at].pc
        redirects[symbol(baseline, label)] = after[new_at].pc
        replacements_found.append((after[new_at:new_at + 14], fuel, bounds, count, result, index, guard))
        old_at, new_at = end, new_at + 14
    keep(len(before))
    require(new_at == len(after), "optimized trailing instructions")
    require(targets.get(baseline.entry) == optimized.entry, "optimized entry")

    def target(pc):
        require(pc in targets, "branch into removed instructions")
        return str(targets[pc])

    for old, new in unchanged:
        args = target(int(old.args)) if old.op.startswith("j") or old.op == "call" else old.args
        require((old.op, args) == (new.op, new.args), "changed instruction outside optimized repeat")
    for label, (pc, size) in baseline.symbols.items():
        new_pc, new_size = optimized.symbols[label]
        require(new_pc == redirects.get(pc, targets.get(pc)) and
                (new_size == 0 if size == 0 else new_pc + new_size == targets.get(pc + size)),
                f"relocated symbol {label}")

    def charge(amount, fuel):
        return [("mov", "(%rsp),%r11"), ("cmpl", f"${amount},(%r11)"),
                ("jb", target(fuel)), ("subl", f"${amount},(%r11)")]

    for rows, fuel, bounds, count, result, index, guard in replacements_found:
        exact(rows, [
            *charge(3, fuel),
            ("mov", f"{index}(%rsp),%ecx"),
            (guard[1].op, guard[1].args), ("jae", target(bounds)),
            (guard[3].op, guard[3].args), ("mov", "(%rdi,%rcx,4),%eax"),
            *charge(4 * count - 3, fuel),
            ("mov", f"%eax,{result}(%rsp)"),
        ], "optimized repeat instructions")
    return len(replacements_found)


def main():
    import argparse
    from pathlib import Path

    from h4e.elf import MAX_ELF, bounded, parse
    from h4e.verify import compare, publish, vectors
    from h4e.wire import read

    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "baseline", "optimized", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    source = read(args.source)
    candidate = bounded(args.optimized, MAX_ELF)
    rewrites = audit_pair(parse(bounded(args.baseline, MAX_ELF)), parse(candidate), source)
    inputs = (*vectors(), *((9, index, fuel) for index in (0, 3, 4)
                            for fuel in (4, 5, 6, 16385, 16386, 16387, 16388)))
    statuses = compare(source, candidate, inputs)
    publish(args.output, candidate)
    print(f"H5_LOOP_ELF: PASS rewrites={rewrites} vectors={sum(statuses)}")


if __name__ == "__main__":
    main()
