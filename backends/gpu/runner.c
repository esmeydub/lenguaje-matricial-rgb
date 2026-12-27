#define _POSIX_C_SOURCE 200809L
#include "runtime.h"

#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <sys/resource.h>

#define MAX_COUNT 4194304u

uint64_t now(void) {
    struct timespec ts;
    if (clock_gettime(CLOCK_MONOTONIC, &ts)) fatal("clock_gettime");
    return (uint64_t)ts.tv_sec * UINT64_C(1000000000) + (uint64_t)ts.tv_nsec;
}

static void *array(uint32_t count, size_t item) {
    void *data = calloc(count ? count : 1, item);
    if (!data) fatal("host allocation");
    return data;
}

static uint32_t next(uint32_t *state) {
    *state ^= *state << 13;
    *state ^= *state >> 17;
    *state ^= *state << 5;
    return *state;
}

static void fill(uint32_t n, uint32_t seed, uint32_t *a, uint32_t *b) {
    for (uint32_t i = 0; i < n; ++i) {
        a[i] = next(&seed) & 0xffffffu;
        b[i] = next(&seed) & 0xffffffu;
        switch (i % 13) {
        case 0: a[i] = b[i] = 0; break;
        case 1: a[i] = 0xffffffu; b[i] = 1; break;
        case 2: a[i] = 0x1000000u; break;
        case 3: b[i] = UINT32_MAX; break;
        case 4: a[i] = 0xfffffeu; b[i] = 1; break;
        default: break;
        }
    }
}

static void verify(uint32_t n, const uint32_t *a, const uint32_t *b,
                   const Value *gpu, const Value *cpu, const char *map) {
    unsigned src[2] = {(unsigned)(map[0] - '0'), (unsigned)(map[1] - '0')};
    for (uint32_t i = 0; i < n; ++i) {
        uint32_t v[2] = {a[i], b[i]};
        uint64_t sum = (uint64_t)v[src[map[2] - '0']] + v[src[map[3] - '0']];
        uint32_t status = a[i] > 0xffffffu || b[i] > 0xffffffu ? 3u : sum > 0xffffffu;
        uint32_t value = status ? 0u : (uint32_t)sum;
        if (gpu[i].value != value || gpu[i].status != status ||
            cpu[i].value != value || cpu[i].status != status) {
            fprintf(stderr, "difference length=%" PRIu32 " index=%" PRIu32 "\n", n, i);
            exit(1);
        }
    }
}

static uint64_t time_cpu(uint32_t n, const uint32_t *a, const uint32_t *b, Value *cpu, unsigned repeats) {
    uint64_t start = now();
    for (unsigned j = 0; j < repeats; ++j) cpu_sum(a, b, cpu, n);
    return (now() - start) / repeats;
}

static void sweep(Device *d, const char *map, int bench) {
    const uint32_t test[] = {1, 2, 127, 128, 129, 255, 256, 257, 4097, 65537};
    const uint32_t sizes[] = {128, 1024, 16384, 65536, 262144, 1048576, MAX_COUNT};
    const uint32_t *selected = bench ? sizes : test;
    unsigned lengths = bench ? sizeof(sizes) / sizeof(*sizes) : sizeof(test) / sizeof(*test);
    for (unsigned s = 0; s < lengths; ++s) {
        uint32_t n = selected[s];
        uint32_t *a = array(n, sizeof(*a)), *b = array(n, sizeof(*b));
        Value *gpu = array(n, sizeof(*gpu)), *cpu = array(n, sizeof(*cpu));
        uint64_t setup = now();
        Job job = job_open(d, n, 128);
        setup = now() - setup;
        VkDeviceSize local = job.input[0].allocation_bytes + job.input[1].allocation_bytes +
                             job.output.allocation_bytes;
        printf("allocation\t%" PRIu32 "\t%" PRIu64 "\t%" PRIu64 "\t%u\n",
               n, local, job.stage.allocation_bytes, job.stage.properties);
        unsigned warm = bench ? 5 : 0, samples = bench ? 21 : 3;
        unsigned cpu_repeats = bench && n < 16384 ? 64 : 1;
        for (unsigned i = 0; i < warm + samples; ++i) {
            fill(n, 161001u + 31u * s + i, a, b);
            uint64_t elapsed;
            Sample sample;
            if (i % 2) {
                elapsed = time_cpu(n, a, b, cpu, cpu_repeats);
                sample = job_run(&job, a, b, gpu);
            } else {
                sample = job_run(&job, a, b, gpu);
                elapsed = time_cpu(n, a, b, cpu, cpu_repeats);
            }
            verify(n, a, b, gpu, cpu, map);
            if (i >= warm) printf("sample\t%" PRIu32 "\t%u\t%" PRIu64 "\t%" PRIu64
                                  "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64
                                  "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\n",
                                  n, i - warm, setup, elapsed, sample.upload_ns, sample.kernel_ns,
                                  sample.download_ns, sample.total_ns, sample.host_upload_ns,
                                  sample.submit_wait_ns, sample.host_download_ns);
        }
        job_close(&job);
        free(cpu);
        free(gpu);
        free(b);
        free(a);
    }
}

static void read_vector(const char *name, uint32_t *output, uint32_t n) {
    FILE *file = fopen(name, "rb");
    if (!file || fread(output, sizeof(*output), n, file) != n ||
        fgetc(file) != EOF || ferror(file) || fclose(file)) fatal("invalid input vector");
}

static void run_vector(Device *d, const char *map, uint32_t n, const char *left, const char *right) {
    uint32_t *a = array(n, sizeof(*a)), *b = array(n, sizeof(*b));
    Value *cpu = array(n, sizeof(*cpu)), *gpu = array(n, sizeof(*gpu));
    read_vector(left, a, n);
    read_vector(right, b, n);
    Job job = job_open(d, n, 128);
    job_run(&job, a, b, gpu);
    cpu_sum(a, b, cpu, n);
    verify(n, a, b, gpu, cpu, map);
    if (fwrite(gpu, sizeof(*gpu), n, stdout) != n || fflush(stdout)) fatal("write output");
    job_close(&job);
    free(cpu);
    free(gpu);
    free(b);
    free(a);
}

int main(int argc, char **argv) {
    if (argc != 5 && argc != 8) fatal("internal runner arguments");
    const char *map = argv[4];
    if (strlen(map) != 4 || strspn(map, "01") != 4) fatal("internal operand map");
    uint64_t start = now();
    Device device = device_open(argv[1], argv[3]);
    uint64_t setup = now() - start;
    if (argc == 8) {
        unsigned long n = strtoul(argv[5], NULL, 10);
        if (!n || n > MAX_COUNT) fatal("vector length");
        run_vector(&device, map, (uint32_t)n, argv[6], argv[7]);
    } else {
        printf("device\t%u\t%s\t%s\t%s\t%u\t%u\t%u\t%" PRIu64 "\n",
               device.properties.deviceType, device.properties.deviceName, device.driver.driverName,
               device.driver.driverInfo, device.properties.apiVersion, device.properties.driverVersion,
               device.timestamp_bits, setup);
        sweep(&device, map, !strcmp(argv[2], "bench"));
        struct rusage usage;
        if (getrusage(RUSAGE_SELF, &usage)) fatal("getrusage");
        printf("rss\t%ld\n", usage.ru_maxrss);
    }
    device_close(&device);
    return 0;
}
