#![forbid(unsafe_code)]
use lmrgb_regions::Region;
#[derive(Debug,PartialEq,Eq)] pub enum Error { Compile, Budget }
const BASE:u64=0x400000;
const OFFSET:usize=176;
const ENTRY:[u8;53]=[0xe8,0x30,0x0,0x0,0x0,0x50,0xb8,0x1,0x0,0x0,0x0,0xbf,0x1,0x0,0x0,0x0,0x48,0x89,0xe6,0xba,0x3,0x0,0x0,0x0,0xf,0x5,0x48,0x83,0xf8,0x3,0x75,0x9,0x31,0xff,0xb8,0x3c,0x0,0x0,0x0,0xf,0x5,0xbf,0x1,0x0,0x0,0x0,0xb8,0x3c,0x0,0x0,0x0,0xf,0x5];
fn u16(b:&mut [u8],i:usize,v:u16){b[i..i+2].copy_from_slice(&v.to_le_bytes())}
fn u32(b:&mut [u8],i:usize,v:u32){b[i..i+4].copy_from_slice(&v.to_le_bytes())}
fn u64(b:&mut [u8],i:usize,v:u64){b[i..i+8].copy_from_slice(&v.to_le_bytes())}
pub fn compile(candidate:usize,input:&[u8],regions:&[Region],id:u32,count:usize,output:usize,max_bytes:usize,max_elf:usize)->Result<Vec<u8>,Error>{
 let overhead=OFFSET+ENTRY.len(); let budget=max_elf.checked_sub(overhead).ok_or(Error::Budget)?;
 let code=match candidate {0=>super::b015a_impl::compile(input,regions,id,count,output,max_bytes,budget).map_err(|_|Error::Compile)?,1=>super::b015e3_impl::compile(input,regions,id,count,output,max_bytes,budget).map_err(|_|Error::Compile)?,2=>super::b015f1_impl::compile(input,regions,id,count,output,max_bytes,budget).map_err(|_|Error::Compile)?,3=>super::b015f2r_impl::compile(input,regions,id,count,output,max_bytes,budget).map_err(|_|Error::Compile)?,4=>super::b015f3_impl::compile(input,regions,id,count,output,max_bytes,budget).map_err(|_|Error::Compile)?,_=>return Err(Error::Compile)};
 let size=overhead.checked_add(code.len()).ok_or(Error::Budget)?;
 let mut b=Vec::new();b.try_reserve_exact(size).map_err(|_|Error::Budget)?;b.resize(OFFSET,0);
 b[..7].copy_from_slice(&[0x7f,b'E',b'L',b'F',2,1,1]);u16(&mut b,16,2);u16(&mut b,18,62);u32(&mut b,20,1);u64(&mut b,24,BASE+OFFSET as u64);u64(&mut b,32,64);u16(&mut b,52,64);u16(&mut b,54,56);u16(&mut b,56,2);
 u32(&mut b,64,1);u32(&mut b,68,5);u64(&mut b,80,BASE);u64(&mut b,88,BASE);u64(&mut b,96,size as u64);u64(&mut b,104,size as u64);u64(&mut b,112,4096);
 u32(&mut b,120,0x6474e551);u32(&mut b,124,6);u64(&mut b,168,16);
 b.extend(ENTRY);b.extend(code);Ok(b)
}
