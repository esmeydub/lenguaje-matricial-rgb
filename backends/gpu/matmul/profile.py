"""RGB matrix multiplication profile and the two native lowerings."""
from pathlib import Path
from struct import Struct
from zlib import crc32

HEADER = Struct("<8sHH")
MAGIC = b"MRGM0001"
PIXELS = bytes((1, 0, 0, 1, 1, 0, 2, 0, 1, 3, 2, 0))
SIZE = HEADER.size + len(PIXELS) + 4
LIMIT = 1024


def encode():
    payload = HEADER.pack(MAGIC, 4, 1) + PIXELS
    return payload + crc32(payload).to_bytes(4, "little")


def decode(path):
    with Path(path).open("rb") as stream:
        data = stream.read(SIZE + 1)
    if len(data) != SIZE or HEADER.unpack_from(data) != (MAGIC, 4, 1):
        raise ValueError("MRGM geometry/version")
    if crc32(data[:-4]) != int.from_bytes(data[-4:], "little"):
        raise ValueError("MRGM CRC32")
    if data[HEADER.size:-4] != PIXELS:
        raise ValueError("MRGM operation, operands or binding")
    return data


def glsl():
    return """#version 450
layout(local_size_x=16,local_size_y=16) in;
layout(set=0,binding=0,std430) readonly buffer Left { uint a[]; };
layout(set=0,binding=1,std430) readonly buffer Right { uint b[]; };
layout(set=0,binding=2,std430) writeonly buffer Output { uint c[]; };
layout(push_constant) uniform Shape { uint packed_shape; };
shared uint left_tile[16][16];
shared uint right_tile[16][16];

void main() {
    uint rows = (packed_shape & 1023u) + 1u;
    uint depth = ((packed_shape >> 10u) & 1023u) + 1u;
    uint cols = ((packed_shape >> 20u) & 1023u) + 1u;
    uint x = gl_LocalInvocationID.x, y = gl_LocalInvocationID.y;
    uint row = gl_GlobalInvocationID.y, col = gl_GlobalInvocationID.x;
    uint value = 0u;
    for (uint base = 0u; base < depth; base += 16u) {
        left_tile[y][x] = row < rows && base + x < depth ? a[row * depth + base + x] : 0u;
        right_tile[y][x] = base + y < depth && col < cols ? b[(base + y) * cols + col] : 0u;
        barrier();
        for (uint i = 0u; i < 16u; ++i)
            value += left_tile[y][i] * right_tile[i][x];
        barrier();
    }
    if (row < rows && col < cols) c[row * cols + col] = value;
}
"""


def c():
    return """#include <stdint.h>
#include <string.h>

static uint32_t end(uint32_t from, uint32_t size, uint32_t limit) {
    return from + size < limit ? from + size : limit;
}

void cpu_multiply(const uint32_t *restrict a, const uint32_t *restrict b,
                  uint32_t *restrict c, uint32_t m, uint32_t k, uint32_t n) {
    memset(c, 0, (size_t)m * n * sizeof(*c));
    for (uint32_t ii = 0; ii < m; ii += 32)
        for (uint32_t jj = 0; jj < n; jj += 128)
            for (uint32_t kk = 0; kk < k; kk += 64)
                for (uint32_t i = ii; i < end(ii, 32, m); ++i)
                    for (uint32_t p = kk; p < end(kk, 64, k); ++p) {
                        uint32_t lhs = a[i * k + p];
                        uint32_t *out = c + (size_t)i * n + jj;
                        const uint32_t *rhs = b + (size_t)p * n + jj;
                        const size_t width = end(jj, 128, n) - jj;
                        for (size_t j = 0; j < width; ++j) out[j] += lhs * rhs[j];
                    }
}
"""
