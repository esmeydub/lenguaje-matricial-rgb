"""Structural instruction audit for the emitted H4-E x86-64 subset."""
from collections import deque
from dataclasses import dataclass
import re

from .elf import Invalid, instructions, require

SLOT = r"(\d*)\(%rsp\)"


def exact(rows, expected, what):
    require([(r.op, r.args) for r in rows] == expected, what)


def number(text, pattern, what):
    match = re.fullmatch(pattern, text)
    require(match is not None, what)
    return int(match[1] or "0")


def symbol(image, label):
    require(label in image.symbols, f"missing {label}")
    return image.symbols[label][0]


def startup(rows, image, entry):
    addr = lambda suffix: str(symbol(image, ".L" + suffix + "_e"))
    read, write, io, done = map(addr, ("read", "write", "io", "exit"))
    exact(rows, [
        ("and", "$18446744073709551600,%rsp"), ("sub", "$32,%rsp"), ("mov", "%rsp,%rsi"),
        ("mov", "$12,%edx"), ("xor", "%eax,%eax"), ("xor", "%edi,%edi"), ("syscall", ""),
        ("cmp", "$18446744073709551612,%rax"), ("je", read), ("test", "%rax,%rax"), ("jle", io),
        ("add", "%rax,%rsi"), ("sub", "%rax,%rdx"), ("jne", read),
        ("mov", "(%rsp),%edi"), ("mov", "4(%rsp),%esi"), ("mov", "8(%rsp),%edx"),
        ("call", str(entry)), ("mov", "%eax,16(%rsp)"), ("mov", "%edx,20(%rsp)"),
        ("lea", "16(%rsp),%rsi"), ("mov", "$8,%edx"), ("mov", "$1,%eax"), ("mov", "$1,%edi"),
        ("syscall", ""), ("cmp", "$18446744073709551612,%rax"), ("je", write),
        ("test", "%rax,%rax"), ("jle", io), ("add", "%rax,%rsi"), ("sub", "%rax,%rdx"),
        ("jne", write), ("xor", "%edi,%edi"), ("jmp", done), ("mov", "$111,%edi"),
        ("mov", "$60,%eax"), ("syscall", ""), ("ud2", ""),
    ], "entry I/O template")
    require([int(read), int(write), int(io), int(done)] == [rows[i].pc for i in (4, 22, 34, 35)],
            "entry I/O destinations")


def wrapper(rows, image, index, body):
    bad = symbol(image, f".L{index}_input")
    exact(rows, [
        ("cmp", "$16777215,%edi"), ("ja", str(bad)), ("cmp", "$16777215,%esi"), ("ja", str(bad)),
        ("cmp", "$1000000,%edx"), ("ja", str(bad)), ("sub", "$8,%rsp"),
        ("mov", "%edx,(%rsp)"), ("mov", "%rsp,%rdx"), ("xor", "%ecx,%ecx"), ("call", str(body)),
        ("add", "$8,%rsp"), ("ret", ""), ("xor", "%eax,%eax"), ("mov", "$3,%edx"), ("ret", ""),
    ], "public ABI")
    require(rows[13].pc == bad, "public error target")


@dataclass(frozen=True)
class Group:
    pc: int
    next_pc: int
    targets: tuple[int, ...]
    reads: int = 0
    writes: int = 0


class Body:
    def __init__(self, rows, image, source, index, destinations):
        require(len(rows) >= 22, "truncated body")
        self.rows = rows
        self.function = source.functions[index]
        self.source = source
        self.index = index
        self.destinations = destinations
        self.labels = {label: symbol(image, f".L{index}_{label}") for label in
                       ("overflow", "zero", "fuel", "bounds", "error", "cleanup")}
        self.indices = {r.pc: i for i, r in enumerate(rows)}
        self.frame = number(rows[0].args, r"\$(\d+),%rsp", "stack prologue")
        require(24 <= self.frame <= 32776 and self.frame % 16 == 8, "frame alignment")
        self.pool = self.frame - 8

    def scalar(self, args, pattern):
        offset = number(args, pattern, "scalar operand")
        require(offset % 4 == 0 and 16 <= offset and offset + 4 <= self.pool, "scalar slot bounds")
        return 1 << (offset // 4)

    def ordinal(self, pc):
        require(pc in self.indices, "target outside body")
        return self.indices[pc]

    def prologue(self):
        exact(self.rows[:6], [
            ("sub", f"${self.frame},%rsp"), ("mov", "%rdx,(%rsp)"), ("mov", "%rcx,8(%rsp)"),
            ("mov", self.rows[3].args), ("mov", self.rows[4].args), ("cld", ""),
        ], "body ABI")
        left = self.scalar(self.rows[3].args, rf"%edi,{SLOT}")
        right = self.scalar(self.rows[4].args, rf"%esi,{SLOT}")
        require(left != right, "overlapping scalar parameters")
        return left | right

    def epilogue(self):
        error, cleanup = (self.ordinal(self.labels[k]) for k in ("overflow", "cleanup"))
        require(error >= 9 and cleanup < len(self.rows) - 3, "invalid body suffix")
        destination = str(self.labels["error"])
        exact(self.rows[error:cleanup], [
            ("mov", "$1,%edx"), ("jmp", destination), ("mov", "$2,%edx"),
            ("jmp", destination), ("mov", "$4,%edx"), ("jmp", destination),
            ("mov", "$5,%edx"), ("xor", "%eax,%eax"),
        ], "error status and clearing")
        require([self.rows[error + v].pc for v in (2, 4, 6, 7)] ==
                [self.labels[k] for k in ("zero", "fuel", "bounds", "error")], "error destinations")
        exact(self.rows[cleanup:cleanup + 2], [("mov", "%eax,%r9d"), ("xor", "%eax,%eax")],
              "cleanup entry")
        exact(self.rows[-3:], [("mov", "%r9d,%eax"), ("add", f"${self.frame},%rsp"), ("ret", "")],
              "restored stack")
        groups = self.rows[cleanup + 2:-3]
        if self.function.mode == 3:
            exact(groups[-3:], [("mov", "8(%rsp),%rdi"), ("mov", f"${self.function.length},%ecx"),
                               ("rep stos", "%eax,(%rdi)")], "consumed buffer cleanup")
            groups = groups[:-3]
        require(len(groups) % 3 == 0, "cleanup grouping")
        end = None
        for i in range(0, len(groups), 3):
            address, count, fill = groups[i:i + 3]
            start = number(address.args, rf"{SLOT},%rdi", "cleanup address")
            length = number(count.args, r"\$(\d+),%ecx", "cleanup length")
            require(address.op == "lea" and count.op == "mov" and fill.op == "rep stos"
                    and fill.args == "%eax,(%rdi)" and start % 4 == 0
                    and 24 <= start and 1 <= length <= 255 and start + 4 * length <= self.frame - 8,
                    "cleanup bounds")
            if end is None:
                self.pool = start
            else:
                require(start == end, "noncontiguous cleanup")
            end = start + 4 * length
        self.pool_end = end if end is not None else self.pool
        return error

    def address(self, row, register, length, write=False, imported=True):
        if row.op == "lea":
            off = number(row.args, rf"{SLOT},%{register}", "local pool address")
            require(off % 4 == 0 and self.pool <= off and off + 4 * length <= self.pool_end,
                    "local pool bounds")
            return False
        require(imported and row.op == "mov" and row.args == f"8(%rsp),%{register}"
                and self.function.mode != 0 and self.function.length == length
                and (not write or self.function.mode in (2, 3)), "imported region authority")
        return True

    def call_group(self, seq):
        a, b, fuel, address, call, test, jump, result = seq
        require(a.op == b.op == result.op == "mov" and call.op == "call", "internal call shape")
        target = int(call.args)
        require(target in self.destinations and self.destinations[target] < self.index, "call order")
        callee = self.source.functions[self.destinations[target]]
        exact([fuel, test, jump], [("mov", "(%rsp),%rdx"), ("test", "%edx,%edx"),
                                   ("jne", str(self.labels["error"]))], "call fuel and error")
        if callee.mode == 0:
            exact([address], [("xor", "%ecx,%ecx")], "scalar call")
        else:
            imported = self.address(address, "rcx", callee.length, write=callee.mode != 1)
            require(not imported or self.function.mode in (3, callee.mode), "imported call mode")
        return self.scalar(a.args, rf"{SLOT},%edi") | self.scalar(b.args, rf"{SLOT},%esi"), (
            self.scalar(result.args, rf"%eax,{SLOT}"))

    def guarded_access(self, seq):
        load, cmp, jump, address, data, *tail = seq
        length = number(cmp.args, r"\$(\d+),%ecx", "index limit")
        exact([jump], [("jae", str(self.labels["bounds"]))], "index guard")
        require(1 <= length <= 255 and cmp.op == "cmp" and load.op == data.op == "mov", "indexed shape")
        reads = self.scalar(load.args, rf"{SLOT},%ecx")
        if not tail:
            exact([data], [("mov", "(%rdi,%rcx,4),%eax")], "indexed load")
            self.address(address, "rdi", length)
        else:
            exact(tail, [("mov", "%eax,(%rdi,%rcx,4)")], "indexed store")
            self.address(address, "rdi", length, write=True)
            reads |= self.scalar(data.args, rf"{SLOT},%eax")
        return reads

    def scalar_step(self, row):
        op, args = row.op, row.args
        if op == "mov":
            if re.fullmatch(rf"{SLOT},%(eax|ecx)", args):
                return self.scalar(args, rf"{SLOT},%(?:eax|ecx)"), 0
            if re.fullmatch(rf"(?:%eax|\$\d+),{SLOT}", args):
                return 0, self.scalar(args, rf"(?:%eax|\$\d+),{SLOT}")
            if re.fullmatch(r"\$\d+,%eax", args):
                return 0, 0
        if op == "movl":
            return 0, self.scalar(args, rf"\$\d+,{SLOT}")
        if op == "cmpl":
            return self.scalar(args, rf"\$0,{SLOT}"), 0
        if op == "cmove":
            return self.scalar(args, rf"{SLOT},%eax"), 0
        if op == "subl":
            word = self.scalar(args, rf"\$1,{SLOT}")
            return word, word
        if (op, args) in {("add", "%ecx,%eax"), ("sub", "%ecx,%eax"), ("mul", "%ecx"),
                         ("test", "%edx,%edx"), ("cmp", "$16777215,%eax"), ("cmp", "%ecx,%eax"),
                         ("setb", "%al"), ("sete", "%al"), ("movzbl", "%al,%eax")}:
            return 0, 0
        raise Invalid(f"unexpected native operand {op} {args}")

    def groups(self, end):
        rows = self.rows
        success = end - 3
        result = self.scalar(rows[success].args, rf"{SLOT},%eax")
        exact(rows[success: end], [("mov", rows[success].args), ("xor", "%edx,%edx"),
                                   ("jmp", str(self.labels["cleanup"]))], "success ABI")
        grouped, at = {}, 6
        while at < success:
            row = rows[at]
            look = rows[at:success]
            ops = tuple(r.op for r in look[:8])
            reads, writes, take, targets = 0, 0, 1, ()
            if row.args == "(%rsp),%r11":
                exact(look[:4], [("mov", "(%rsp),%r11"), ("cmpl", "$0,(%r11)"),
                                 ("je", str(self.labels["fuel"])), ("subl", "$1,(%r11)")], "fuel gate")
                take = 4
            elif row.op == "mov" and row.args.endswith(",%edi"):
                require(len(look) >= 8, "truncated call")
                reads, writes = self.call_group(look[:8])
                take = 8
            elif ops[:3] == ("mov", "cmp", "jae"):
                require(len(look) >= 5, "truncated memory guard")
                take = 5 if look[4].args == "(%rdi,%rcx,4),%eax" else 6
                require(len(look) >= take, "truncated store")
                reads = self.guarded_access(look[:take])
            elif row.op in ("mov", "lea") and row.args.endswith(",%rdi"):
                require(len(look) >= 3, "truncated fill")
                length = number(look[1].args, r"\$(\d+),%ecx", "fill length")
                require(1 <= length <= 255, "fill size")
                exact(look[1:3], [("mov", f"${length},%ecx"), ("rep stos", "%eax,(%rdi)")], "fill")
                self.address(row, "rdi", length, write=True, imported=self.function.mode == 3)
                take = 3
            elif (row.op, row.args) == ("test", "%ecx,%ecx"):
                exact(look[:4], [("test", "%ecx,%ecx"), ("je", str(self.labels["zero"])),
                                 ("xor", "%edx,%edx"), ("div", "%ecx")], "division guard")
                take = 4
            elif (row.op, row.args) == ("xor", "%eax,%eax"):
                require(len(look) > 1 and look[1].op in ("lea", "mov")
                        and look[1].args.endswith(",%rdi"), "clear outside fill")
            elif row.op in ("ja", "jb", "jne") and int(row.args) == self.labels["overflow"]:
                pass
            elif row.op in ("je", "jmp"):
                target = int(row.args)
                pos = self.ordinal(target)
                require(6 <= pos <= success, "control exits body")
                if pos <= at:
                    require(row.op == "jmp" and rows[at - 1].op == "subl" and rows[pos].op == "cmpl"
                            and rows[at - 1].args == rows[pos].args.replace("$0,", "$1,", 1)
                            and rows[pos + 1].op == "je" and rows[pos + 2].args == "(%rsp),%r11",
                            "unbounded backedge")
                targets = (target,)
            else:
                reads, writes = self.scalar_step(row)
            next_pc = rows[at + take].pc
            if row.op != "jmp":
                targets += (next_pc,)
            grouped[row.pc] = Group(row.pc, next_pc, targets, reads, writes)
            at += take
        row = rows[success]
        grouped[row.pc] = Group(row.pc, rows[end].pc, (), result)
        for group in grouped.values():
            require(all(pc in grouped for pc in group.targets), "branch into a guard or operand sequence")
        return grouped

    def audit(self):
        end = self.epilogue()
        initial = self.prologue()
        grouped = self.groups(end)
        pending = deque([self.rows[6].pc])
        known = {self.rows[6].pc: initial}
        while pending:
            pc = pending.popleft()
            group = grouped[pc]
            require(group.reads & known[pc] == group.reads, "read from uninitialized scalar slot")
            outgoing = known[pc] | group.writes
            for target in group.targets:
                merged = outgoing & known.get(target, outgoing)
                if known.get(target) != merged:
                    known[target] = merged
                    pending.append(target)
        calls = {self.destinations[int(row.args)] for row in self.rows if row.op == "call"}
        return self.frame, self.pool_end - self.pool, calls


def audit(image, source):
    rows = instructions(image)
    starts = {r.pc: i for i, r in enumerate(rows)}
    symbols = image.symbols
    end = image.entry + len(image.code)
    starts[end] = len(rows)

    def span(a, b):
        require(a in starts and b in starts and a < b, "unaligned span")
        return rows[starts[a]:starts[b]]

    bodies = {symbol(image, f".L{i}_body"): i for i in range(len(source.functions))}
    require(len(bodies) == len(source.functions), "duplicate body address")
    base = [symbol(image, f".L{i}_body") for i in range(len(source.functions))]
    first = [symbol(image, f"mrg_c2_{i}") if f.public else base[i]
             for i, f in enumerate(source.functions)]
    require(symbols["_start"][1] == first[0] - image.entry, "entry size")
    startup(span(image.entry, first[0]), image, first[source.entry])
    depths = []
    for index, f in enumerate(source.functions):
        body = base[index]
        stop = (first + [end])[index + 1]
        if f.public:
            require(f.mode == 0 and symbols[f"mrg_c2_{index}"][1] == body - first[index], "wrapper size")
            wrapper(span(first[index], body), image, index, body)
        frame, pool, calls = Body(span(body, stop), image, source, index, bodies).audit()
        stack = 8 + frame + max((depths[i][0] for i in calls), default=0)
        memory = pool + max((depths[i][1] for i in calls), default=0)
        depth = 1 + max((depths[i][2] for i in calls), default=0)
        require(stack + 16 <= 65536 and memory <= 8192 and depth <= 16, "cumulative native limits")
        depths.append((stack, memory, depth))
    return len(rows)
