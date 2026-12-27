mod decode;
mod encode;

pub use decode::decode;
pub use encode::encode;

use crate::b016h4d_flow::Function;

const MAGIC: &[u8; 8] = b"MRGE0001";
const HEADER: usize = 16;
const MAX_WIDTH: usize = 8192;
const MAX_FUNCTIONS: usize = 64;
pub const MAX_FILE: usize = HEADER + 3 * MAX_WIDTH * MAX_FUNCTIONS + 4;

pub struct Image {
    pub entry: usize,
    pub functions: Vec<Function>,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Error {
    Header,
    Integrity,
    Geometry,
    Truncated,
    Value,
    Grammar,
    Limit,
}

fn crc32(data: &[u8]) -> u32 {
    let mut crc = !0u32;
    for &byte in data {
        crc ^= u32::from(byte);
        for _ in 0..8 {
            crc = (crc >> 1) ^ (0xedb88320 & 0u32.wrapping_sub(crc & 1));
        }
    }
    !crc
}

fn word(bytes: &[u8]) -> usize {
    (usize::from(bytes[0]) << 16) | (usize::from(bytes[1]) << 8) | usize::from(bytes[2])
}
