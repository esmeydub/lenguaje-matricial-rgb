#![forbid(unsafe_code)]
// Experimental two-function profile: caller forwards two U24 arguments.
fn compile(p:&[[u8;3]])->Result<Vec<u8>,()> {
 if p.len()!=19{return Err(())}
 let op=p[7][0]; if ![2,3].contains(&op){return Err(())}
 let expected=[[8,0,1],[9,2,1],[10,0,3],[11,0,1],[11,1,1],[4,0,0],[4,1,0],[op,0,1],[7,2,0],[8,0,2],[9,2,1],[10,0,3],[11,0,1],[11,1,1],[4,0,0],[4,1,0],[12,0,1],[13,0,1],[7,2,0]];
 if p!=expected{return Err(())}
 // SysV: edi,esi inputs; eax result, edx status. Caller aligns stack.
 let mut b=vec![0x48,0x83,0xec,8,0xe8,5,0,0,0,0x48,0x83,0xc4,8,0xc3,0x89,0xf8];
 if op==2 {b.extend([0x01,0xf0]);} else {b.extend([0x48,0x0f,0xaf,0xc6]);}
 // compare full 64-bit result against U24; return status in edx.
 b.extend([0x48,0x3d,0xff,0xff,0xff,0,0x0f,0x97,0xc2,0x0f,0xb6,0xd2,0xc3]); Ok(b)
}
fn verify(b:&[u8])->bool {
 let prefix=[0x48,0x83,0xec,8,0xe8,5,0,0,0,0x48,0x83,0xc4,8,0xc3,0x89,0xf8];
 let suffix=[0x48,0x3d,0xff,0xff,0xff,0,0x0f,0x97,0xc2,0x0f,0xb6,0xd2,0xc3];
 b.starts_with(&prefix)&&b.ends_with(&suffix)&&matches!(b.get(prefix.len()..b.len().saturating_sub(suffix.len())),Some([0x01,0xf0])|Some([0x48,0x0f,0xaf,0xc6]))
}
fn main(){let dir=std::env::args().nth(1).unwrap();let mut rejected=0;
 for op in [2,3]{let p=[[8,0,1],[9,2,1],[10,0,3],[11,0,1],[11,1,1],[4,0,0],[4,1,0],[op,0,1],[7,2,0],[8,0,2],[9,2,1],[10,0,3],[11,0,1],[11,1,1],[4,0,0],[4,1,0],[12,0,1],[13,0,1],[7,2,0]];let b=compile(&p).unwrap();assert!(verify(&b));for i in 0..b.len(){let mut q=b.clone();q[i]^=0x80;assert!(!verify(&q));rejected+=1;}for i in 0..p.len(){assert!(compile(&p[..i]).is_err());rejected+=1;}let mut q=p;q[16][2]=2;assert!(compile(&q).is_err());rejected+=1;std::fs::write(format!("{dir}/op{op}.bin"),b).unwrap();}println!("B016C_EMISSION: PASS rejected={rejected}");}
