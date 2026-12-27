#include <inttypes.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

enum { MAX_U24 = 16777215, MAX_FUEL = 1000000 };
enum { OK, OVERFLOW, DIV_ZERO, BAD_INPUT, EXHAUSTED };
typedef void (*Entry)(uint32_t, uint32_t, uint32_t);
uint64_t invoke_c1(Entry entry, uint32_t a, uint32_t b, uint32_t fuel);

extern void mrg_c1_1(uint32_t, uint32_t, uint32_t);
extern void mrg_c1_2(uint32_t, uint32_t, uint32_t);
extern void mrg_c1_3(uint32_t, uint32_t, uint32_t);
extern void mrg_c1_4(uint32_t, uint32_t, uint32_t);
extern void mrg_c1_5(uint32_t, uint32_t, uint32_t);
extern void mrg_c1_6(uint32_t, uint32_t, uint32_t);
extern void mrg_c1_7(uint32_t, uint32_t, uint32_t);
extern void mrg_c1_8(uint32_t, uint32_t, uint32_t);
extern void mrg_c1_9(uint32_t, uint32_t, uint32_t);
extern void mrg_c1_10(uint32_t, uint32_t, uint32_t);
extern void mrg_c1_11(uint32_t, uint32_t, uint32_t);
extern void mrg_c1_12(uint32_t, uint32_t, uint32_t);

static const Entry entries[] = {
    NULL, mrg_c1_1, mrg_c1_2, mrg_c1_3, mrg_c1_4, mrg_c1_5, mrg_c1_6,
    mrg_c1_7, mrg_c1_8, mrg_c1_9, mrg_c1_10, mrg_c1_11, mrg_c1_12
};

typedef struct {
    uint32_t value;
    unsigned status;
} Result;

static bool pay(uint32_t *fuel, unsigned cost) {
    if (*fuel < cost) {
        return false;
    }
    *fuel -= cost;
    return true;
}

static Result arithmetic(unsigned op, uint32_t a, uint32_t b) {
    uint64_t value;
    switch (op) {
    case 0: value = (uint64_t)a + b; break;
    case 1:
        if (!b) return (Result){0, DIV_ZERO};
        value = a / b;
        break;
    case 2: value = (uint64_t)a * b; break;
    case 10:
        if (b > a) return (Result){0, OVERFLOW};
        value = a - b;
        break;
    default: abort();
    }
    if (value > MAX_U24) return (Result){0, OVERFLOW};
    return (Result){(uint32_t)value, OK};
}

/* Separate C models of the public fixtures. A compound cost is used only
 * when the intervening steps cannot fail before arithmetic. */
static Result oracle(unsigned id, uint32_t a, uint32_t b, uint32_t fuel) {
    const Result exhausted = {0, EXHAUSTED};
    if (a > MAX_U24 || b > MAX_U24 || fuel > MAX_FUEL)
        return (Result){0, BAD_INPUT};
    switch (id) {
    case 1: case 2: case 10:
        return pay(&fuel, 1) ? arithmetic(id, a, b) : exhausted;
    case 3:
        if (!pay(&fuel, 2)) return exhausted;
        if (!a) return (Result){b, OK};
        return pay(&fuel, 2) ? arithmetic(1, a, b) : exhausted;
    case 4:
        if (!pay(&fuel, 2)) return exhausted;
        if (a == b) return (Result){a, OK};
        return pay(&fuel, 2) ? arithmetic(2, a, b) : exhausted;
    case 9: {
        if (!pay(&fuel, 1)) return exhausted;
        Result r = arithmetic(1, a, b);
        if (r.status == OK && !a) r.value = b;
        return r;
    }
    case 11: return (Result){a, OK};
    default: break;
    }

    if (id == 12 && !pay(&fuel, 1)) return exhausted;
    if (!pay(&fuel, 1)) return exhausted;
    const unsigned iterations[] = {0, 1, 4096, 2};
    unsigned count = iterations[id == 12 ? 3 : id - 5];
    for (unsigned i = 0; i < count; ++i) {
        bool combined = id == 8 || id == 12;
        if (!pay(&fuel, combined ? 5 : 3)) return exhausted;
        Result r = arithmetic(combined && a >= b ? 1 : 0, a, b);
        if (r.status != OK) return r;
        a = r.value;
    }
    return (Result){a, OK};
}

static unsigned counts[5];
static void expect(unsigned id, uint32_t a, uint32_t b, uint32_t fuel, Result result) {
    uint64_t actual = invoke_c1(entries[id], a, b, fuel);
    uint64_t expected = ((uint64_t)result.status << 32) | result.value;
    if (actual != expected) {
        fprintf(stderr, "fixture %u (%" PRIu32 ",%" PRIu32 ",%" PRIu32
                "): got %016" PRIx64 ", expected %016" PRIx64 "\n",
                id, a, b, fuel, actual, expected);
        exit(EXIT_FAILURE);
    }
    ++counts[result.status];
}

int main(void) {
    const uint32_t values[] = {0, 1, 2, 3, 255, 256, 4096, 65535, MAX_U24 - 1,
                               MAX_U24, MAX_U24 + 1, UINT32_MAX};
    const uint32_t budgets[] = {0, 1, 2, 3, 4, 5, 10, 11, 12, 12288, 12289,
                                MAX_FUEL, MAX_FUEL + 1, UINT32_MAX};
    for (unsigned id = 1; id < sizeof(entries) / sizeof(entries[0]); ++id) {
        for (unsigned a = 0; a < sizeof(values) / sizeof(values[0]); ++a)
            for (unsigned b = 0; b < sizeof(values) / sizeof(values[0]); ++b)
                for (unsigned f = 0; f < sizeof(budgets) / sizeof(budgets[0]); ++f)
                    expect(id, values[a], values[b], budgets[f],
                           oracle(id, values[a], values[b], budgets[f]));
    }
    expect(3, 0, 0, 2, (Result){0, OK});
    expect(3, 1, 0, 4, (Result){0, DIV_ZERO});
    expect(4, MAX_U24, MAX_U24, 2, (Result){MAX_U24, OK});
    expect(4, MAX_U24, MAX_U24 - 1, 4, (Result){0, OVERFLOW});
    expect(7, 0, 1, 12288, (Result){0, EXHAUSTED});
    expect(7, 0, 1, 12289, (Result){4096, OK});
    expect(9, 0, 0, 1, (Result){0, DIV_ZERO});
    expect(12, 0, 3, 11, (Result){0, EXHAUSTED});
    expect(12, 0, 3, 12, (Result){1, OK});
    printf("B016H4C1_NATIVE: PASS cases=%u ok=%u overflow=%u division_zero=%u input=%u fuel=%u\n",
           counts[0] + counts[1] + counts[2] + counts[3] + counts[4],
           counts[OK], counts[OVERFLOW], counts[DIV_ZERO], counts[BAD_INPUT], counts[EXHAUSTED]);
}
