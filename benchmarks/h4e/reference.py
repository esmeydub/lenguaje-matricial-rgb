"""Independent reference execution of the MRGE RGB records.

This interpreter models logical regions as Python lists. It uses neither
native stack offsets nor the Rust decoder, allocator or assembler templates.
"""
from .elf import Invalid, require

U24 = 0xffffff


class Trap(Exception):
    pass


def checked(value):
    if not 0 <= value <= U24:
        raise Trap(1)
    return value


def expression(nodes, args, output):
    values = []
    for _, op, *operands in nodes:
        if op == 0:
            value = args[operands[0]]
        elif op == 1:
            value = checked(operands[0])
        else:
            left, right = (values[i] for i in operands[:2])
            if op == 2:
                value = checked(left + right)
            elif op == 3:
                value = checked(left - right)
            elif op == 4:
                value = checked(left * right)
            elif op == 5:
                if right == 0:
                    raise Trap(2)
                value = left // right
            elif op == 6:
                value = int(left < right)
            elif op == 7:
                value = int(left == right)
            else:
                value = right if left else values[operands[2]]
        values.append(value)
    return values[output]


def clear(region):
    region[:] = [0] * len(region)


class Runtime:
    def __init__(self, source, fuel):
        self.source = source
        self.fuel = fuel

    def charge(self):
        if self.fuel == 0:
            raise Trap(4)
        self.fuel -= 1

    def invoke(self, index, args, imported=None):
        function = self.source.functions[index]
        require((function.mode == 0 and imported is None) or
                (imported is not None and len(imported) == function.length), "reference interface")
        memory = Memory(function.mode, imported)
        try:
            return self.block(function.body, args, memory, index)
        finally:
            for region in memory.owned.values():
                clear(region)
            if function.mode == 3:
                clear(imported)

    def block(self, block, args, memory, caller):
        require(len(args) == len(block.params), "reference block arguments")
        values = list(args)
        for op, *fields in block.steps:
            self.charge()
            if op == 0:
                refs, types, result, nodes = fields
                require(len(refs) == len(types), "reference expression signature")
                values.append(expression(nodes, [values[i] for i in refs], result))
            elif op == 1:
                target, a, b, transfer, handle = fields
                require(target < caller, "reference call order")
                mode = self.source.functions[target].mode
                region = memory.transfer(transfer, handle, mode)
                values.append(self.invoke(target, (values[a], values[b]), region))
            elif op == 2:
                choice, yes, no = fields
                refs, body = yes if values[choice] else no
                values.append(self.block(body, [values[i] for i in refs], memory, caller))
            elif op == 3:
                count, initial, (refs, body) = fields
                state = values[initial]
                captured = tuple(values[i] for i in refs)
                for _ in range(count):
                    self.charge()
                    state = self.block(body, (state, *captured), memory, caller)
                values.append(state)
            else:
                result = memory.step(op, fields, values)
                if op == 9:
                    values.append(result)
        return values[block.output]


class Memory:
    def __init__(self, mode, imported):
        self.owned = {0: imported} if mode == 3 else {}
        self.loans = {0: (imported, mode == 2)} if mode in (1, 2) else {}
        self.incoming_loan = mode in (1, 2)

    def consume(self, owner):
        region = self.owned[owner]
        require(all(data is not region for data, _ in self.loans.values()), "reference live loan")
        return self.owned.pop(owner)

    def transfer(self, transfer, handle, mode):
        if transfer == 2:
            require(mode == 3, "reference take mode")
            return self.consume(handle)
        if transfer == 1:
            region, writable = self.loans[handle]
            require(mode == (2 if writable else 1), "reference loan mode")
            return region
        require(mode == 0, "reference scalar mode")
        return None

    def step(self, op, fields, values):
        if op == 4:
            owner, length, init = fields
            require(owner not in self.owned and 1 <= length <= 255, "reference create")
            self.owned[owner] = [values[init]] * length
        elif op == 5:
            owner, handle, mode = fields
            region = self.owned[owner]
            require(handle not in self.loans and mode <= 1, "reference borrow")
            require(all(data is not region or not (writable or mode)
                        for data, writable in self.loans.values()), "reference shared loan")
            self.loans[handle] = (region, bool(mode))
        elif op == 6:
            handle, = fields
            require(handle != 0 or not self.incoming_loan, "reference incoming loan")
            self.loans.pop(handle)
        elif op == 7:
            owner, new = fields
            require(new not in self.owned, "reference move")
            self.owned[new] = self.consume(owner)
        elif op == 8:
            clear(self.consume(fields[0]))
        else:
            handle, ref, *store = fields
            region, writable = self.loans[handle]
            require(not store or writable, "reference write")
            index = values[ref]
            if not 0 <= index < len(region):
                raise Trap(5)
            if store:
                region[index] = values[store[0]]
            else:
                return region[index]
        return None


def evaluate(source, left, right, fuel):
    if not (0 <= left <= U24 and 0 <= right <= U24 and 0 <= fuel <= 1_000_000):
        return 0, 3
    try:
        return Runtime(source, fuel).invoke(source.entry, (left, right)), 0
    except Trap as error:
        return 0, error.args[0]
    except (IndexError, KeyError) as error:
        raise Invalid("reference invalid region or value") from error
