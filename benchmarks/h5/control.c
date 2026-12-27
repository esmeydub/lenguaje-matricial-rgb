#include <stdint.h>

enum { U24 = 0xffffff, MAX_FUEL = 1000000 };
enum { OVERFLOW = 1, DIV_ZERO, INPUT, FUEL, BOUNDS };

static inline uint64_t error(unsigned status) { return (uint64_t)status << 32; }
static inline uint64_t checked(uint32_t result) {
    return result <= U24 ? result : error(OVERFLOW);
}
static inline int valid(uint32_t a, uint32_t b, uint32_t fuel) {
    return ((a | b) <= U24) && fuel <= MAX_FUEL;
}

uint64_t h5_add(uint32_t a, uint32_t b, uint32_t fuel) {
    if (!valid(a, b, fuel)) return error(INPUT);
    if (!fuel) return error(FUEL);
    return checked(a + b);
}

uint64_t h5_dispatch(uint32_t units, uint32_t capacity, uint32_t fuel) {
    if (!valid(units, capacity, fuel)) return error(INPUT);
    if (fuel < 2) return error(FUEL);
    if (!capacity) return error(DIV_ZERO);
    const uint32_t boxes = units / capacity + (units % capacity != 0);
    if (fuel < 12) return error(FUEL);
    return checked(boxes + boxes / 10 + (boxes % 10 != 0));
}

uint64_t h5_flow(uint32_t a, uint32_t b, uint32_t fuel) {
    if (!valid(a, b, fuel)) return error(INPUT);
    if (fuel < 4) return error(FUEL);
    if (b >= 4) return error(BOUNDS);
    const int writes = a < b;
    uint32_t value = writes ? b : a;
    const uint32_t before_loop = writes ? 17 : 16;
    if (fuel < before_loop) return error(FUEL);
    fuel -= before_loop;
    for (unsigned i = 0; i < 2; ++i) {
        if (fuel < 3) return error(FUEL);
        if (value == U24) return error(OVERFLOW);
        if (fuel < 7) return error(FUEL);
        fuel -= 7;
        ++value;
    }
    return fuel ? value : error(FUEL);
}

uint64_t h5_transfer(uint32_t a, uint32_t b, uint32_t fuel) {
    if (!valid(a, b, fuel)) return error(INPUT);
    if (fuel < 5) return error(FUEL);
    if (b >= 4) return error(BOUNDS);
    if (fuel < 6) return error(FUEL);
    if (!b) return error(DIV_ZERO);
    return fuel >= 13 ? a / b : error(FUEL);
}

uint64_t h5_loop(uint32_t a, uint32_t b, uint32_t fuel) {
    if (!valid(a, b, fuel)) return error(INPUT);
    if (fuel < 5) return error(FUEL);
    if (b >= 4) return error(BOUNDS);
    return fuel >= 16387 ? a : error(FUEL);
}
