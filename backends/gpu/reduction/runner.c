#define _POSIX_C_SOURCE 200809L
#include "job.h"

#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
#include <time.h>

uint64_t now(void) {
    struct timespec ts;
    if (clock_gettime(CLOCK_MONOTONIC, &ts)) fatal("clock_gettime");
    return (uint64_t)ts.tv_sec * UINT64_C(1000000000) + (uint64_t)ts.tv_nsec;
}

static uint32_t *allocate(uint32_t n) {
    uint32_t *input = malloc((size_t)n * sizeof(*input));
    if (!input) fatal("input allocation");
    return input;
}

static uint32_t random_word(uint32_t *state) {
    *state ^= *state << 13;
    *state ^= *state >> 17;
    *state ^= *state << 5;
    return *state;
}

static Scalar reference(const uint32_t *input, uint32_t n) {
    uint64_t total = 0;
    for (uint32_t i = 0; i < n; ++i) {
        if (input[i] >= (1u << 24)) return (Scalar){0, 0, 3};
        total += input[i];
    }
    return (Scalar){(uint32_t)total, (uint32_t)(total >> 32), 0};
}

static void verify(Scalar gpu, uint64_t cpu, uint32_t status, Scalar wanted) {
    if (gpu.low != wanted.low || gpu.high != wanted.high || gpu.status != wanted.status ||
        cpu != ((uint64_t)wanted.high << 32 | wanted.low) || status != wanted.status)
        fatal("reduction differs from independent reference");
}

static void run_file(Device *d, const char *path, uint32_t count) {
    uint32_t *input = allocate(count);
    FILE *file = fopen(path, "rb");
    if (!file || fread(input, sizeof(*input), count, file) != count ||
        fgetc(file) != EOF || ferror(file) || fclose(file)) fatal("invalid input vector");
    Reduction reduction = reduction_open(d, count);
    Scalar out;
    reduction_run(&reduction, input, &out);
    uint32_t status;
    uint64_t cpu = cpu_reduce(input, count, &status);
    verify(out, cpu, status, reference(input, count));
    if (fwrite(&out, sizeof(out), 1, stdout) != 1 || fflush(stdout)) fatal("write scalar");
    reduction_close(&reduction);
    free(input);
}

static void sweep(Device *device, int bench) {
    const uint32_t tests[] = {1, 2, 255, 256, 257, 511, 512, 513, 4097, 65537, 524289, REDUCE_MAX_COUNT};
    const uint32_t sizes[] = {128, 1024, 16384, 65536, 262144, 1048576, REDUCE_MAX_COUNT};
    const uint32_t *selected = bench ? sizes : tests;
    unsigned lengths = bench ? sizeof(sizes) / sizeof(*sizes) : sizeof(tests) / sizeof(*tests);
    for (unsigned size = 0; size < lengths; ++size) {
        uint32_t n = selected[size];
        uint32_t *input = allocate(n);
        uint64_t setup = now();
        Reduction r = reduction_open(device, n);
        setup = now() - setup;
        const Job *job = &r.base;
        uint64_t local = job->input[0].allocation_bytes + job->input[1].allocation_bytes +
                         job->output.allocation_bytes;
        printf("allocation\t%u\t%" PRIu64 "\t%" PRIu64 "\t%u\t%u\t%" PRIu64 "\n",
               n, local, job->stage.allocation_bytes, job->stage.properties, r.groups, setup);
        unsigned warmups = bench ? 5 : 0, samples = bench ? 21 : 5;
        for (unsigned i = 0; i < warmups + samples; ++i) {
            uint32_t seed = 162001u + 31u * size + i;
            for (uint32_t j = 0; j < n; ++j)
                input[j] = !bench && i == 1 ? 0xffffffu : random_word(&seed) & 0xffffffu;
            if (!bench && i >= 2) input[i == 2 ? 0 : i == 3 ? n / 2 : n - 1] = UINT32_MAX;
            Scalar gpu;
            uint32_t status;
            unsigned repeats = bench && n < 16384 ? 64 : 1;
            Sample sample;
            if (i % 2 == 0) sample = reduction_run(&r, input, &gpu);
            uint64_t start = now(), cpu = 0;
            for (unsigned k = 0; k < repeats; ++k) cpu = cpu_reduce(input, n, &status);
            uint64_t cpu_ns = (now() - start) / repeats;
            if (i % 2 != 0) sample = reduction_run(&r, input, &gpu);
            verify(gpu, cpu, status, reference(input, n));
            if (i >= warmups) printf("sample\t%u\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64
                "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\n",
                n, cpu_ns, sample.upload_ns, sample.kernel_ns, sample.download_ns, sample.total_ns,
                sample.host_upload_ns, sample.submit_wait_ns, sample.host_download_ns);
        }
        reduction_close(&r);
        free(input);
    }
}

int main(int argc, char **argv) {
    if (argc != 4 && argc != 6) fatal("internal reduction runner arguments");
    uint64_t start = now();
    Device device = device_open(argv[1], argv[3]);
    uint64_t setup = now() - start;
    if (argc == 6) {
        unsigned long count = strtoul(argv[4], NULL, 10);
        if (!count || count > REDUCE_MAX_COUNT) fatal("reduction count");
        run_file(&device, argv[5], (uint32_t)count);
    } else {
        printf("device\t%u\t%s\t%s\t%s\t%u\t%u\t%u\t%" PRIu64 "\n",
               device.properties.deviceType, device.properties.deviceName, device.driver.driverName,
               device.driver.driverInfo, device.properties.apiVersion, device.properties.driverVersion,
               device.timestamp_bits, setup);
        sweep(&device, !strcmp(argv[2], "bench"));
        struct rusage usage;
        if (getrusage(RUSAGE_SELF, &usage)) fatal("getrusage");
        printf("rss\t%ld\n", usage.ru_maxrss);
    }
    device_close(&device);
    return 0;
}
