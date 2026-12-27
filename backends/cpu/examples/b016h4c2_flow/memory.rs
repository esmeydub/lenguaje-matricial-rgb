use super::ir::{Error, Handle, Interface, Mode, Transfer, IMPORT};

pub const HANDLES: usize = 16;

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Place {
    Local(usize),
    Imported,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Region {
    pub place: Place,
    pub len: u8,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
struct Loan {
    region: Region,
    mode: Mode,
    external: bool,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct State {
    owners: [Option<(Handle, Region)>; HANDLES],
    loans: [Option<(Handle, Loan)>; HANDLES],
}

impl State {
    pub fn entry(interface: Interface) -> Result<Self, Error> {
        let mut state = Self {
            owners: [None; HANDLES],
            loans: [None; HANDLES],
        };
        match interface {
            Interface::Scalar => {}
            Interface::Take(len) if len != 0 => {
                state.owners[0] = Some((
                    IMPORT,
                    Region {
                        place: Place::Imported,
                        len,
                    },
                ));
            }
            Interface::Loan(mode, len) if len != 0 => {
                state.loans[0] = Some((
                    IMPORT,
                    Loan {
                        region: Region {
                            place: Place::Imported,
                            len,
                        },
                        mode,
                        external: true,
                    },
                ));
            }
            _ => return Err(Error::Interface),
        }
        Ok(state)
    }

    pub fn exit(interface: Interface) -> Result<Self, Error> {
        match interface {
            Interface::Take(_) => Self::entry(Interface::Scalar),
            other => Self::entry(other),
        }
    }

    pub fn create(&mut self, owner: Handle, region: Region) -> Result<(), Error> {
        let slot = self
            .owners
            .get_mut(owner.0 as usize)
            .ok_or(Error::Lifetime)?;
        if slot.is_some() {
            return Err(Error::Lifetime);
        }
        *slot = Some((owner, region));
        Ok(())
    }

    fn owner(&self, handle: Handle) -> Result<Region, Error> {
        get(&self.owners, handle)
    }

    fn loan(&self, handle: Handle) -> Result<Loan, Error> {
        get(&self.loans, handle)
    }

    pub fn borrow(&mut self, owner: Handle, loan: Handle, mode: Mode) -> Result<(), Error> {
        let region = self.owner(owner)?;
        for (_, active) in self.loans.iter().flatten() {
            if active.region == region && (active.mode == Mode::Write || mode == Mode::Write) {
                return Err(Error::Permission);
            }
        }
        let slot = self.loans.get_mut(loan.0 as usize).ok_or(Error::Lifetime)?;
        if slot.is_some() {
            return Err(Error::Lifetime);
        }
        *slot = Some((
            loan,
            Loan {
                region,
                mode,
                external: false,
            },
        ));
        Ok(())
    }

    pub fn end(&mut self, handle: Handle) -> Result<(), Error> {
        if self.loan(handle)?.external {
            return Err(Error::Permission);
        }
        self.loans[handle.0 as usize] = None;
        Ok(())
    }

    pub fn access(&self, handle: Handle, write: bool) -> Result<Region, Error> {
        let loan = self.loan(handle)?;
        if write && loan.mode != Mode::Write {
            return Err(Error::Permission);
        }
        Ok(loan.region)
    }

    pub fn consume(&mut self, owner: Handle) -> Result<Region, Error> {
        let region = self.owner(owner)?;
        if self
            .loans
            .iter()
            .flatten()
            .any(|(_, loan)| loan.region == region)
        {
            return Err(Error::Permission);
        }
        self.owners[owner.0 as usize] = None;
        Ok(region)
    }

    pub fn transfer(
        &mut self,
        transfer: Transfer,
        interface: Interface,
    ) -> Result<Option<Region>, Error> {
        match (transfer, interface) {
            (Transfer::None, Interface::Scalar) => Ok(None),
            (Transfer::Loan(handle), Interface::Loan(mode, len)) => {
                let loan = self.loan(handle)?;
                if loan.mode != mode || loan.region.len != len {
                    return Err(Error::Interface);
                }
                Ok(Some(loan.region))
            }
            (Transfer::Take(handle), Interface::Take(len)) => {
                if self.owner(handle)?.len != len {
                    return Err(Error::Interface);
                }
                Ok(Some(self.consume(handle)?))
            }
            _ => Err(Error::Interface),
        }
    }
}

fn get<T: Copy>(table: &[Option<(Handle, T)>; HANDLES], handle: Handle) -> Result<T, Error> {
    match table.get(handle.0 as usize).copied().flatten() {
        Some((active, value)) if active == handle => Ok(value),
        Some(_) => Err(Error::Generation),
        None => Err(Error::Lifetime),
    }
}
