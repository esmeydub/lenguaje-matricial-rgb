#include <assert.h>
#include <inttypes.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

enum { MAX_U24 = 16777215, MAX_FUEL = 1000000 };
enum { OK, OVERFLOW, DIV_ZERO, BAD_INPUT, EXHAUSTED, BOUNDS };
typedef void (*Entry)(uint32_t, uint32_t, uint32_t);
typedef uint64_t (*Probe)(uint32_t *, uint32_t, uint32_t, uint32_t);

/* Same public register contract as C1. Its bridge checks nonvolatile registers and RSP. */
extern uint64_t invoke_c1(Entry, uint32_t, uint32_t, uint32_t);
extern void mrg_c2_3(uint32_t, uint32_t, uint32_t);
extern void mrg_c2_4(uint32_t, uint32_t, uint32_t);
extern void mrg_c2_5(uint32_t, uint32_t, uint32_t);
extern void mrg_c2_6(uint32_t, uint32_t, uint32_t);
extern void mrg_c2_7(uint32_t, uint32_t, uint32_t);
extern void mrg_c2_9(uint32_t, uint32_t, uint32_t);
extern void mrg_c2_10(uint32_t, uint32_t, uint32_t);
extern void mrg_c2_11(uint32_t, uint32_t, uint32_t);
extern uint64_t probe_read_c2(uint32_t *, uint32_t, uint32_t, uint32_t);
extern uint64_t probe_write_c2(uint32_t *, uint32_t, uint32_t, uint32_t);
extern uint64_t probe_take_c2(uint32_t *, uint32_t, uint32_t, uint32_t);
extern uint64_t probe_relay_c2(uint32_t *, uint32_t, uint32_t, uint32_t);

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

/* Separate reference for arithmetic, memory values and charged steps. Costs
 * are grouped only across operations that cannot fail before the next event. */
static Result flow(uint32_t a, uint32_t b, uint32_t fuel) {
    uint32_t cells[4] = {a, a, a, a};
    if (!pay(&fuel, 4)) return exhausted;
    if (b >= 4) return bounds;
    if (!pay(&fuel, 7)) return exhausted;
    const bool writes = cells[b] < b;
    if (!pay(&fuel, writes ? 5 : 4)) return exhausted;
    if (writes) cells[b] = b;
    if (!pay(&fuel, 1)) return exhausted;
    for (unsigned i = 0; i < 2; ++i) {
        if (!pay(&fuel, 3)) return exhausted;
        if (cells[b] == MAX_U24) return (Result){0, OVERFLOW};
        if (!pay(&fuel, 4)) return exhausted;
        ++cells[b];
    }
    return pay(&fuel, 1) ? (Result){cells[b], OK} : exhausted;
}

static Result oracle(unsigned id, uint32_t a, uint32_t b, uint32_t fuel) {
    if (a > MAX_U24 || b > MAX_U24 || fuel > MAX_FUEL) return (Result){0, BAD_INPUT};
    switch (id) {
    case 3: return flow(a, b, fuel);
    case 4: case 9:
        if (!pay(&fuel, 5)) return exhausted;
        if (b >= 4) return bounds;
        if (!pay(&fuel, 1)) return exhausted;
        if (!b) return (Result){0, DIV_ZERO};
        return pay(&fuel, id == 4 ? 7 : 2) ? (Result){a / b, OK} : exhausted;
    case 5:
        if (!pay(&fuel, 3)) return exhausted;
        return pay(&fuel, b < 4 ? 5 : 1) ? (Result){a, OK} : exhausted;
    case 6: return pay(&fuel, 3) ? (Result){a, OK} : exhausted;
    case 7:
        if (!pay(&fuel, 5)) return exhausted;
        if (b >= 4) return bounds;
        return pay(&fuel, 16387 - 5) ? (Result){a, OK} : exhausted;
    case 10:
        if (!pay(&fuel, 1)) return exhausted;
        for (unsigned i = 0; i < 2; ++i) {
            if (!pay(&fuel, 4)) return exhausted;
            if (a == MAX_U24) return (Result){0, OVERFLOW};
            ++a;
            if (!pay(&fuel, 1)) return exhausted;
            if (b >= 4) return bounds;
            if (!pay(&fuel, 3)) return exhausted;
        }
        return (Result){a, OK};
    case 11:
        if (!pay(&fuel, 3)) return exhausted;
        if (b >= 255) return bounds;
        return pay(&fuel, 2) ? (Result){a, OK} : exhausted;
    default: abort();
    }
}

static unsigned counts[6];
static void differential(unsigned id, Entry entry, uint32_t a, uint32_t b, uint32_t fuel) {
    Result result = oracle(id, a, b, fuel);
    uint64_t actual = invoke_c1(entry, a, b, fuel);
    if (actual != packed(result)) {
        fprintf(stderr, "fixture %u (%" PRIu32 ",%" PRIu32 ",%" PRIu32
                "): got %016" PRIx64 ", expected %016" PRIx64 "\n",
                id, a, b, fuel, actual, packed(result));
        exit(EXIT_FAILURE);
    }
    ++counts[result.error];
}

static void probe(Probe call, uint32_t a, uint32_t b, uint32_t fuel, Result expected,
                  const uint32_t values[4]) {
    uint32_t cells[] = {0xdeadbeef, 2, 4, 6, 8, 0xcafefeed};
    assert(call(cells + 1, a, b, fuel) == packed(expected));
    assert(cells[0] == 0xdeadbeef && cells[5] == 0xcafefeed);
    for (unsigned i = 0; i < 4; ++i) assert(cells[i + 1] == values[i]);
}

int main(void) {
    const uint32_t values[] = {0, 1, 2, 3, 4, 5, 254, 255, MAX_U24 - 1, MAX_U24, MAX_U24 + 1};
    const uint32_t budgets[] = {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 12, 13, 16, 17, 30, 31, 32,
                                16386, 16387, MAX_FUEL, MAX_FUEL + 1};
    const unsigned ids[] = {3, 4, 5, 6, 7, 9, 10, 11};
    const Entry entries[] = {mrg_c2_3, mrg_c2_4, mrg_c2_5, mrg_c2_6, mrg_c2_7, mrg_c2_9,
                             mrg_c2_10, mrg_c2_11};
    for (unsigned i = 0; i < sizeof(ids) / sizeof(ids[0]); ++i)
        for (unsigned a = 0; a < sizeof(values) / sizeof(values[0]); ++a)
            for (unsigned b = 0; b < sizeof(values) / sizeof(values[0]); ++b)
                for (unsigned f = 0; f < sizeof(budgets) / sizeof(budgets[0]); ++f)
                    differential(ids[i], entries[i], values[a], values[b], budgets[f]);

    const uint32_t cleared[] = {0, 0, 0, 0};
    const uint32_t intact[] = {2, 4, 6, 8};
    const uint32_t written[] = {2, 9, 6, 8};
    probe(probe_take_c2, 9, 1, 5, (Result){9, OK}, cleared);
    probe(probe_take_c2, 9, 0, 5, (Result){0, DIV_ZERO}, cleared);
    probe(probe_take_c2, 9, 4, 5, bounds, cleared);
    probe(probe_take_c2, 9, 1, 0, exhausted, cleared);
    probe(probe_take_c2, 9, 1, 2, exhausted, cleared);
    probe(probe_relay_c2, 9, 1, 6, (Result){9, OK}, cleared);
    probe(probe_relay_c2, 9, 1, 1, exhausted, cleared);
    probe(probe_relay_c2, 9, 1, 0, exhausted, cleared);
    probe(probe_read_c2, 9, 3, 1, (Result){8, OK}, intact);
    probe(probe_read_c2, 9, 4, 1, bounds, intact);
    probe(probe_write_c2, 9, 1, 2, (Result){9, OK}, written);
    probe(probe_write_c2, 9, 1, 1, exhausted, written);
    probe(probe_write_c2, 9, 4, 2, bounds, intact);

    printf("B016H4C2_NATIVE: PASS cases=%u ok=%u overflow=%u division_zero=%u input=%u fuel=%u bounds=%u\n",
           counts[0] + counts[1] + counts[2] + counts[3] + counts[4] + counts[5],
           counts[OK], counts[OVERFLOW], counts[DIV_ZERO], counts[BAD_INPUT], counts[EXHAUSTED], counts[BOUNDS]);
    puts("B016H4C2_CLEANUP: PASS probes=13");
}
