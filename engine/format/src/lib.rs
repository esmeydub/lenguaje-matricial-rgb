#![forbid(unsafe_code)]
use lmrgb_matrix::Matrix;
const MAGIC: &[u8;8] = b"LMRGB001";
pub const HEADER: usize = 24;
#[derive(Debug, PartialEq, Eq)]
pub enum Error { Header, Dimensions, Length, Budget, Allocation, Matrix(lmrgb_matrix::Error) }
pub fn encode(m: &Matrix, budget: usize) -> Result<Vec<u8>, Error> {
    let (w,h)=m.dimensions();
    let w=u64::try_from(w).map_err(|_|Error::Dimensions)?;
    let h=u64::try_from(h).map_err(|_|Error::Dimensions)?;
    let n=HEADER.checked_add(m.bytes().len()).ok_or(Error::Length)?;
    if n>budget {return Err(Error::Budget);}
    let mut out=Vec::new();
    out.try_reserve_exact(n).map_err(|_|Error::Allocation)?;
    out.extend_from_slice(MAGIC); out.extend_from_slice(&w.to_le_bytes());
    out.extend_from_slice(&h.to_le_bytes()); out.extend_from_slice(m.bytes()); Ok(out)
}
pub fn decode(input: &[u8], budget: usize) -> Result<Matrix, Error> {
    if input.len()<HEADER || &input[..8]!=MAGIC {return Err(Error::Header);}
    let dim=|s:&[u8]| -> Result<usize,Error> {
        let a:[u8;8]=s.try_into().map_err(|_|Error::Header)?;
        usize::try_from(u64::from_le_bytes(a)).map_err(|_|Error::Dimensions)
    };
    let w=dim(&input[8..16])?; let h=dim(&input[16..24])?;
    if w==0 || h==0 {return Err(Error::Dimensions);}
    let n=w.checked_mul(h).and_then(|v|v.checked_mul(3)).ok_or(Error::Dimensions)?;
    if n>budget || n>isize::MAX as usize {return Err(Error::Budget);}
    if input.len()-HEADER!=n {return Err(Error::Length);}
    let mut bytes=Vec::new(); bytes.try_reserve_exact(n).map_err(|_|Error::Allocation)?;
    bytes.extend_from_slice(&input[HEADER..]);
    Matrix::from_bytes(w,h,bytes,budget).map_err(Error::Matrix)
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test] fn exact() {
        let b:Vec<u8>=(0..=255).cycle().take(768).collect();
        let m=Matrix::from_bytes(16,16,b.clone(),768).unwrap();
        let e=encode(&m,792).unwrap(); assert_eq!(e.len(),792);
        let d=decode(&e,768).unwrap(); assert_eq!(d.dimensions(),(16,16)); assert_eq!(d.bytes(),b.as_slice());
        assert_eq!(encode(&d,792).unwrap(),e);
    }
    #[test] fn invalid() {
        let m=Matrix::new(2,2,12).unwrap(); let e=encode(&m,36).unwrap();
        assert!(encode(&m,35).is_err()); assert!(decode(&e,11).is_err());
        for n in 0..e.len(){assert!(decode(&e[..n],12).is_err());}
        let mut a=e.clone(); a.push(0); assert!(decode(&a,12).is_err());
        let mut a=e.clone(); a[0]^=1; assert!(decode(&a,12).is_err());
        let mut a=e.clone(); a[8..16].fill(0); assert!(decode(&a,12).is_err());
        let mut a=e.clone(); a[8..24].fill(255); assert!(decode(&a,12).is_err());
    }
    #[test] fn payload_mutation_is_not_authentication(){
        let m=Matrix::new(1,1,3).unwrap(); let mut e=encode(&m,27).unwrap(); e[24]=255;
        assert_eq!(decode(&e,3).unwrap().bytes(), &[255,0,0]);
    }
}
