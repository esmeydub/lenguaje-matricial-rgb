#![no_std]
#![forbid(unsafe_code)]

const U24: u32 = 0xffffff;
const MAX_FUEL: u32 = 1_000_000;
const OVERFLOW: u64 = 1 << 32;
const DIV_ZERO: u64 = 2 << 32;
const INPUT: u64 = 3 << 32;
const FUEL: u64 = 4 << 32;
const BOUNDS: u64 = 5 << 32;

fn valid(a: u32, b: u32, fuel: u32) -> bool {
    (a | b) <= U24 && fuel <= MAX_FUEL
}

fn checked(result: u32) -> u64 {
    if result <= U24 {
        u64::from(result)
    } else {
        OVERFLOW
    }
}

#[panic_handler]
fn panic(_: &core::panic::PanicInfo<'_>) -> ! {
    loop {
        core::hint::spin_loop();
    }
}

#[inline(never)]
pub extern "C" fn h5_add(a: u32, b: u32, fuel: u32) -> u64 {
    if !valid(a, b, fuel) {
        return INPUT;
    }
    if fuel == 0 {
        return FUEL;
    }
    checked(a + b)
}

#[inline(never)]
pub extern "C" fn h5_dispatch(units: u32, capacity: u32, fuel: u32) -> u64 {
    if !valid(units, capacity, fuel) {
        return INPUT;
    }
    if fuel < 2 {
        return FUEL;
    }
    if capacity == 0 {
        return DIV_ZERO;
    }
    let boxes = units.div_ceil(capacity);
    if fuel < 12 {
        return FUEL;
    }
    checked(boxes + boxes.div_ceil(10))
}

#[inline(never)]
pub extern "C" fn h5_flow(a: u32, b: u32, mut fuel: u32) -> u64 {
    if !valid(a, b, fuel) {
        return INPUT;
    }
    if fuel < 4 {
        return FUEL;
    }
    if b >= 4 {
        return BOUNDS;
    }
    let mut value = a.max(b);
    let before_loop = if a < b { 17 } else { 16 };
    if fuel < before_loop {
        return FUEL;
    }
    fuel -= before_loop;
    for _ in 0..2 {
        if fuel < 3 {
            return FUEL;
        }
        if value == U24 {
            return OVERFLOW;
        }
        if fuel < 7 {
            return FUEL;
        }
        fuel -= 7;
        value += 1;
    }
    if fuel == 0 {
        FUEL
    } else {
        u64::from(value)
    }
}

#[inline(never)]
pub extern "C" fn h5_transfer(a: u32, b: u32, fuel: u32) -> u64 {
    if !valid(a, b, fuel) {
        return INPUT;
    }
    if fuel < 5 {
        return FUEL;
    }
    if b >= 4 {
        return BOUNDS;
    }
    if fuel < 6 {
        return FUEL;
    }
    if b == 0 {
        return DIV_ZERO;
    }
    if fuel >= 13 {
        u64::from(a / b)
    } else {
        FUEL
    }
}

#[inline(never)]
pub extern "C" fn h5_loop(a: u32, b: u32, fuel: u32) -> u64 {
    if !valid(a, b, fuel) {
        return INPUT;
    }
    if fuel < 5 {
        return FUEL;
    }
    if b >= 4 {
        return BOUNDS;
    }
    if fuel >= 16387 {
        u64::from(a)
    } else {
        FUEL
    }
}
