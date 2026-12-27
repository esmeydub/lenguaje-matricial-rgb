"""The RGB reduction profile and its two lowerings."""
from pathlib import Path
from struct import Struct
from zlib import crc32

HEADER = Struct("<8sHH")
MAGIC = b"MRGR0001"
U24_MAX = (1 << 24) - 1
MAX_COUNT = 1 << 22
PIXELS = bytes((1, 0, 0, 2, 0, 0, 3, 1, 0))
SIZE = HEADER.size + len(PIXELS) + 4


def encode():
    payload = HEADER.pack(MAGIC, 3, 1) + PIXELS
    return payload + crc32(payload).to_bytes(4, "little")


def decode(path):
    with Path(path).open("rb") as stream:
        data = stream.read(SIZE + 1)
    if len(data) != SIZE or HEADER.unpack_from(data) != (MAGIC, 3, 1):
        raise ValueError("MRGR geometry/version")
    if crc32(data[:-4]) != int.from_bytes(data[-4:], "little"):
        raise ValueError("MRGR CRC32")
    if data[HEADER.size:-4] != PIXELS:
        raise ValueError("MRGR operation, type or buffer")
    return data


def reference(values):
    return (0, 3) if any(value > U24_MAX for value in values) else (sum(values), 0)


def glsl():
    return """#version 450
layout(local_size_x=256) in;
layout(set=0,binding=0,std430) readonly buffer Input { uint source[]; };
layout(set=0,binding=1,std430) buffer Scratch { uvec4 partials[]; };
layout(set=0,binding=2,std430) writeonly buffer Output { uint words[]; };
layout(push_constant) uniform Shape { uint shape; };
shared uvec4 group_sum[256];

uvec4 combine(uvec4 a, uvec4 b) {
    uint carry;
    uint low = uaddCarry(a.x, b.x, carry);
    return uvec4(low, a.y + b.y + carry, a.z | b.z, 0);
}

void main() {
    bool finish = (shape & 0x80000000u) != 0;
    bool direct = (shape & 0x40000000u) != 0;
    uint n = shape & 0x3fffffffu;
    uint lane = gl_LocalInvocationID.x;
    uint stride = gl_NumWorkGroups.x * gl_WorkGroupSize.x;
    uvec4 value = uvec4(0);
    if (finish) {
        for (uint i = lane; i < n; i += stride) value = combine(value, partials[i]);
    } else {
        for (uint i = gl_GlobalInvocationID.x; i < n; i += stride) {
            uint item = source[i];
            value = combine(value, uvec4(item, 0, item & 0xff000000u, 0));
        }
    }
    group_sum[lane] = value;
    barrier();
    for (uint width = 128; width != 0; width >>= 1) {
        if (lane < width) group_sum[lane] = combine(group_sum[lane], group_sum[lane + width]);
        barrier();
    }
    if (lane == 0) {
        value = group_sum[0];
        if (finish || direct) {
            bool valid = value.z == 0;
            words[0] = valid ? value.x : 0;
            words[1] = valid ? value.y : 0;
            words[2] = valid ? 0 : 3;
        } else {
            partials[gl_WorkGroupID.x] = value;
        }
    }
}
"""


def c():
    return """#include <stdint.h>

uint64_t cpu_reduce(const uint32_t *input, uint32_t count, uint32_t *status) {
    uint64_t sum = 0;
    uint32_t bits = 0;
    for (uint32_t i = 0; i < count; ++i) {
        sum += input[i];
        bits |= input[i];
    }
    *status = bits > 0xffffffu ? 3 : 0;
    return *status ? 0 : sum;
}
"""
