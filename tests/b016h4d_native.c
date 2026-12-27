#include <inttypes.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

enum { MAX_U24 = 16777215, MAX_FUEL = 1000000 };
enum { OK, OVERFLOW, DIV_ZERO, BAD_INPUT, EXHAUSTED, BOUNDS };
typedef void (*Entry)(uint32_t, uint32_t, uint32_t);
extern uint64_t invoke_c1(Entry, uint32_t, uint32_t, uint32_t);

typedef struct {
    uint32_t value;
    unsigned error;
} Result;

static const Result exhausted = {0, EXHAUSTED};
static const Result bounds = {0, BOUNDS};

static uint64_t packed(Result result) {
    return ((uint64_t)result.error << 32) | result.value;
}

static bool pay(uint32_t *fuel, unsigned cost) {
    if (*fuel < cost) return false;
    *fuel -= cost;
    return true;
}

extern void mrg_c2_12(uint32_t, uint32_t, uint32_t);
extern void mrg_c2_13(uint32_t, uint32_t, uint32_t);
extern void mrg_c2_14(uint32_t, uint32_t, uint32_t);
extern void mrg_c2_15(uint32_t, uint32_t, uint32_t);
extern void mrg_c2_17(uint32_t, uint32_t, uint32_t);

static Result add_checked(uint32_t a, uint32_t b) {
    uint64_t sum = (uint64_t)a + b;
    return sum <= MAX_U24 ? (Result){(uint32_t)sum, OK} : (Result){0, OVERFLOW};
}

static Result reference(unsigned id, uint32_t a, uint32_t b, uint32_t fuel) {
    if (a > MAX_U24 || b > MAX_U24 || fuel > MAX_FUEL) return (Result){0, BAD_INPUT};
    switch (id) {
    case 12:
        if (!pay(&fuel, 3)) return exhausted;
        if (b >= 255) return bounds;
        return pay(&fuel, 8) ? add_checked(a, b) : exhausted;
    case 13:
        return pay(&fuel, 14) ? add_checked(a, a < b ? b : a) : exhausted;
    case 14:
        if (!pay(&fuel, 3)) return exhausted;
        for (unsigned iteration = 0; iteration < 3; ++iteration) {
            if (!pay(&fuel, 4)) return exhausted;
            if (b >= 96) return bounds;
            if (!pay(&fuel, 2)) return exhausted;
        }
        return pay(&fuel, 6) ? (Result){a, OK} : exhausted;
    case 15:
        if (!pay(&fuel, 5)) return exhausted;
        if (b >= 4) return bounds;
        return pay(&fuel, 7) ? add_checked(a, b) : exhausted;
    case 17:
        if (!pay(&fuel, 6)) return exhausted;
        if (b >= 24) return bounds;
        return pay(&fuel, 7) ? add_checked(a, b) : exhausted;
    default:
        abort();
    }
}

int main(void) {
    const uint32_t values[] = {0, 1, 3, 4, 23, 24, 63, 64, 95, 96, 254, 255,
                               MAX_U24 - 1, MAX_U24, MAX_U24 + 1};
    const uint32_t budgets[] = {0, 2, 3, 4, 5, 6, 10, 11, 12, 13, 14, 26, 27,
                                MAX_FUEL, MAX_FUEL + 1};
    const unsigned ids[] = {12, 13, 14, 15, 17};
    const Entry entries[] = {mrg_c2_12, mrg_c2_13, mrg_c2_14, mrg_c2_15, mrg_c2_17};
    unsigned statuses[6] = {0};
    unsigned total = 0;
    for (unsigned i = 0; i < sizeof(ids) / sizeof(ids[0]); ++i) {
        for (unsigned a = 0; a < sizeof(values) / sizeof(values[0]); ++a) {
            for (unsigned b = 0; b < sizeof(values) / sizeof(values[0]); ++b) {
                for (unsigned f = 0; f < sizeof(budgets) / sizeof(budgets[0]); ++f) {
                    Result expected = reference(ids[i], values[a], values[b], budgets[f]);
                    uint64_t actual = invoke_c1(entries[i], values[a], values[b], budgets[f]);
                    if (actual != packed(expected)) {
                        fprintf(stderr, "fixture %u (%" PRIu32 ",%" PRIu32 ",%" PRIu32
                                "): got %016" PRIx64 ", expected %016" PRIx64 "\n",
                                ids[i], values[a], values[b], budgets[f], actual, packed(expected));
                        return EXIT_FAILURE;
                    }
                    ++statuses[expected.error];
                    ++total;
                }
            }
        }
    }
    printf("B016H4D_NATIVE: PASS cases=%u ok=%u overflow=%u input=%u fuel=%u bounds=%u\n",
           total, statuses[OK], statuses[OVERFLOW], statuses[BAD_INPUT],
           statuses[EXHAUSTED], statuses[BOUNDS]);
}
