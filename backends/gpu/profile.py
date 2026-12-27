"""Decode the bounded MRG RGB vector profile and lower to CPU C or Vulkan GLSL."""
from dataclasses import dataclass
from pathlib import Path
from struct import Struct
from zlib import crc32

HEADER = Struct("<8sHH")
MAGIC = b"MRGV0001"
LENGTH = HEADER.size + 12 + 4
GROUP = 128
U24 = 0xffffff


@dataclass(frozen=True)
class VectorAdd:
    first: int
    second: int
    left: int
    right: int

    def evaluate(self, a, b):
        if max(a, b) > U24:
            return 0, 3
        inputs = (a, b)
        regs = (inputs[self.first], inputs[self.second])
        total = regs[self.left] + regs[self.right]
        return (0, 1) if total > U24 else (total, 0)


def decode(path):
    with Path(path).open("rb") as stream:
        data = stream.read(LENGTH + 1)
    if len(data) != LENGTH or HEADER.unpack_from(data) != (MAGIC, 4, 1):
        raise ValueError("MRGV geometry/version")
    if crc32(data[:-4]) != int.from_bytes(data[-4:], "little"):
        raise ValueError("MRGV CRC32")
    load_a, load_b, add, store = (data[i:i + 3] for i in range(HEADER.size, LENGTH - 4, 3))
    if load_a[0] != 1 or load_b[0] != 1 or {load_a[1], load_b[1]} != {0, 1}:
        raise ValueError("MRGV read bindings")
    if load_a[2] or load_b[2] or add[0] != 2 or max(add[1:]) > 1:
        raise ValueError("MRGV operands")
    if store != bytes((3, 2, 0)):
        raise ValueError("MRGV write binding/result")
    return VectorAdd(load_a[1], load_b[1], add[1], add[2])


def encode(first=0, second=1, left=0, right=1):
    data = HEADER.pack(MAGIC, 4, 1) + bytes((1, first, 0, 1, second, 0, 2, left, right, 3, 2, 0))
    return data + crc32(data).to_bytes(4, "little")


def statements(ir):
    return f"""    uint v0 = input{ir.first}[i], v1 = input{ir.second}[i];
    uint sum = v{ir.left} + v{ir.right};
    uint status = (v0 > 16777215u || v1 > 16777215u) ? 3u : (sum > 16777215u ? 1u : 0u);
    output_vector[i] = VALUE(status == 0u ? sum : 0u, status);"""


def glsl(ir):
    return f"""#version 450
layout(local_size_x={GROUP}) in;
layout(set=0,binding=0,std430) readonly buffer InputA {{ uint input0[]; }};
layout(set=0,binding=1,std430) readonly buffer InputB {{ uint input1[]; }};
layout(set=0,binding=2,std430) writeonly buffer Output {{ uvec2 output_vector[]; }};
layout(push_constant) uniform Shape {{ uint length; }};
#define VALUE(value, status) uvec2(value, status)
void main() {{
    uint i = gl_GlobalInvocationID.x;
    if (i >= length) return;
{statements(ir)}
}}
"""


def c(ir):
    return f"""#include <stdint.h>
#include <stddef.h>
typedef uint32_t uint;
typedef struct {{ uint32_t value, status; }} Value;
_Static_assert(sizeof(Value) == 8, "output ABI");
#define VALUE(value, status) ((Value){{value, status}})
void cpu_sum(const uint32_t *restrict input0, const uint32_t *restrict input1,
             Value *restrict output_vector, uint32_t n) {{
    for (uint32_t i = 0; i < n; ++i) {{
{statements(ir)}
    }}
}}
"""
