#define _GNU_SOURCE
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

typedef uint64_t (*Kernel)(uint32_t, uint32_t, uint32_t);
typedef struct { uint32_t a, b, fuel; } Input;
_Static_assert(sizeof(Input) == 12, "ABI");

extern uint64_t h5_add(uint32_t, uint32_t, uint32_t);
extern uint64_t h5_dispatch(uint32_t, uint32_t, uint32_t);
extern uint64_t h5_flow(uint32_t, uint32_t, uint32_t);
extern uint64_t h5_transfer(uint32_t, uint32_t, uint32_t);
extern uint64_t h5_loop(uint32_t, uint32_t, uint32_t);

static Kernel select_kernel(const char *name) {
    if (!strcmp(name, "add")) return h5_add;
    if (!strcmp(name, "dispatch")) return h5_dispatch;
    if (!strcmp(name, "flow")) return h5_flow;
    if (!strcmp(name, "transfer")) return h5_transfer;
    if (!strcmp(name, "loop")) return h5_loop;
    return NULL;
}

static uint64_t now(void) {
    struct timespec ts;
    if (clock_gettime(CLOCK_MONOTONIC_RAW, &ts) != 0) exit(125);
    return (uint64_t)ts.tv_sec * UINT64_C(1000000000) + (uint64_t)ts.tv_nsec;
}

static uint64_t batch(Kernel kernel, const Input *inputs, size_t count, unsigned repeats) {
    uint64_t hash = 0;
    for (unsigned j = 0; j < repeats; ++j)
        for (size_t i = 0; i < count; ++i)
            hash = hash * UINT64_C(1099511628211)
                 + kernel(inputs[i].a, inputs[i].b, inputs[i].fuel);
    return hash;
}

int main(int argc, char **argv) {
    if (argc != 4) return 125;
    const Kernel kernel = select_kernel(argv[1]);
    const unsigned repeats = (unsigned)strtoul(argv[2], NULL, 10);
    const unsigned samples = (unsigned)strtoul(argv[3], NULL, 10);
    static Input inputs[4096];
    size_t count = 0;
    while (count < sizeof(inputs) / sizeof(inputs[0])) {
        size_t read = fread(&inputs[count], 1, sizeof(Input), stdin);
        if (read == 0) break;
        if (read != sizeof(Input)) return 125;
        ++count;
    }
    if (!kernel || count == 0 || ferror(stdin) || fgetc(stdin) != EOF) return 125;
    if (samples == 0) {
        for (size_t i = 0; i < count; ++i) {
            uint64_t result = kernel(inputs[i].a, inputs[i].b, inputs[i].fuel);
            if (fwrite(&result, sizeof(result), 1, stdout) != 1) return 125;
        }
        return 0;
    }
    if (repeats == 0) return 125;
    for (unsigned i = 0; i < 4; ++i) {
        const uint64_t warm = batch(kernel, inputs, count, repeats);
        __asm__ volatile("" : : "r"(warm) : "memory");
    }
    for (unsigned i = 0; i < samples; ++i) {
        uint64_t start = now();
        uint64_t hash = batch(kernel, inputs, count, repeats);
        uint64_t duration = now() - start;
        printf("%" PRIu64 " %" PRIx64 "\n", duration, hash);
    }
}
