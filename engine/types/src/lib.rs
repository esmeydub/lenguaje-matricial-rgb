#![forbid(unsafe_code)]
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Type { Bool, U8, U16, U24, U32, U64, I32, I64, F32, F64, Rgb24 }
impl Type {
    pub fn bytes(self) -> usize { match self { Self::Bool|Self::U8=>1, Self::U16=>2, Self::U24|Self::Rgb24=>3, Self::U32|Self::I32|Self::F32=>4, _=>8 } }
    pub fn valid(self, b:&[u8])->bool { b.len()==self.bytes() && (self!=Self::Bool || b[0]<=1) }
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Error { Budget, Invalid, State, Type, Allocation }
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Event { Create(Type), Read{object:usize,ty:Type}, EndRead{object:usize}, Write{object:usize,ty:Type}, EndWrite{object:usize}, Move{object:usize}, Drop{object:usize} }
#[derive(Clone, Copy, Debug)]
struct Slot { ty:Type, readers:usize, writer:bool, live:bool }
/// Straight-line abstract ownership trace. Object identities are monotonic slots.
/// Move consumes an identity and creates a fresh one, never reusing old slots.
pub fn validate(events:&[Event], max_events:usize, max_slots:usize)->Result<(),Error>{
    if events.len()>max_events {return Err(Error::Budget)}
    let mut slots:Vec<Slot>=Vec::new();
    for &event in events {
        if let Event::Create(ty)=event {
            if slots.len()>=max_slots{return Err(Error::Budget)}
            slots.try_reserve(1).map_err(|_|Error::Allocation)?;
            slots.push(Slot{ty,readers:0,writer:false,live:true}); continue;
        }
        let object=match event {Event::Read{object,..}|Event::Write{object,..}|Event::EndRead{object}|Event::EndWrite{object}|Event::Move{object}|Event::Drop{object}=>object, Event::Create(_)=>return Err(Error::Invalid)};
        let s=slots.get_mut(object).ok_or(Error::Invalid)?;
        if !s.live{return Err(Error::State)}
        match event {
            Event::Read{ty,..}=>{if s.ty!=ty{return Err(Error::Type)} if s.writer{return Err(Error::State)} s.readers=s.readers.checked_add(1).ok_or(Error::Budget)?;},
            Event::EndRead{..}=>{s.readers=s.readers.checked_sub(1).ok_or(Error::State)?;},
            Event::Write{ty,..}=>{if s.ty!=ty{return Err(Error::Type)} if s.writer||s.readers!=0{return Err(Error::State)} s.writer=true;},
            Event::EndWrite{..}=>{if !s.writer{return Err(Error::State)} s.writer=false;},
            Event::Drop{..}|Event::Move{..}=>{if s.writer||s.readers!=0{return Err(Error::State)} let ty=s.ty; s.live=false; if matches!(event,Event::Move{..}) {if slots.len()>=max_slots{return Err(Error::Budget)} slots.try_reserve(1).map_err(|_|Error::Allocation)?; slots.push(Slot{ty,readers:0,writer:false,live:true});}},
            Event::Create(_)=>return Err(Error::Invalid),
        }
    }
    if slots.iter().any(|s|s.live){return Err(Error::State)} Ok(())
}
#[cfg(test)] mod tests {
 use super::*; use Event::*; use Type::*;
 #[test] fn widths(){assert!(U24.valid(&[255;3]));assert!(!U24.valid(&[0;4]));assert!(!Bool.valid(&[2]));assert!(!Bool.valid(&[]));assert!(F64.valid(&[0;8]));assert_ne!(U24,Rgb24);}
 #[test] fn shared_then_exclusive(){assert_eq!(validate(&[Create(U24),Read{object:0,ty:U24},Read{object:0,ty:U24},EndRead{object:0},EndRead{object:0},Write{object:0,ty:U24},EndWrite{object:0},Move{object:0},Drop{object:1}],9,2),Ok(()));}
 #[test] fn conflicts(){for e in [Write{object:0,ty:U8},Drop{object:0},Move{object:0}]{assert_eq!(validate(&[Create(U8),Read{object:0,ty:U8},e],3,2),Err(Error::State));} assert_eq!(validate(&[Create(U8),Write{object:0,ty:U8},Read{object:0,ty:U8}],3,1),Err(Error::State));}
 #[test] fn invalid_lifetime(){assert_eq!(validate(&[Create(U8),Move{object:0},Read{object:0,ty:U8}],3,2),Err(Error::State));assert_eq!(validate(&[Create(U8),Drop{object:0},Drop{object:0}],3,1),Err(Error::State));assert_eq!(validate(&[Create(U8)],1,1),Err(Error::State));assert_eq!(validate(&[EndRead{object:0}],1,1),Err(Error::Invalid));}
 #[test] fn types_and_budget(){assert_eq!(validate(&[Create(U24),Read{object:0,ty:Rgb24}],2,1),Err(Error::Type));assert_eq!(validate(&[Create(U8)],0,1),Err(Error::Budget));assert_eq!(validate(&[Create(U8),Move{object:0}],2,1),Err(Error::Budget));}
}
