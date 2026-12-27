#define _POSIX_C_SOURCE 200809L
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#ifdef WITH_GPU
#if defined(MATRIX)
#include "../gpu/matmul/job.h"
#elif defined(REDUCTION)
#include "../gpu/reduction/job.h"
#else
#include "../gpu/runtime.h"
#endif
#else
#include <stdint.h>
#if defined(MATRIX)
void cpu_multiply(const uint32_t *, const uint32_t *, uint32_t *, uint32_t, uint32_t, uint32_t);
#elif defined(REDUCTION)
typedef struct { uint32_t low, high, status; } Scalar;
uint64_t cpu_reduce(const uint32_t *, uint32_t, uint32_t *);
#else
typedef struct { uint32_t value, status; } Value;
void cpu_sum(const uint32_t *, const uint32_t *, Value *, uint32_t);
#endif
#endif

typedef struct {
    uint32_t m, k, n;
    size_t left, right, output;
} Request;

static void fail(const char *message) {
    fprintf(stderr, "%s\n", message);
    exit(1);
}

uint64_t now(void) {
    struct timespec ts;
    if (clock_gettime(CLOCK_MONOTONIC, &ts)) fail("clock_gettime");
    return (uint64_t)ts.tv_sec * UINT64_C(1000000000) + (uint64_t)ts.tv_nsec;
}

static Request request(uint32_t m, uint32_t k, uint32_t n) {
#if defined(MATRIX)
    if (!m || !k || !n || m > 1024 || k > 1024 || n > 1024) fail("invalid shape");
    return (Request){m, k, n, (size_t)m * k * 4, (size_t)k * n * 4, (size_t)m * n * 4};
#elif defined(REDUCTION)
    if (m > 4194304) fail("invalid vector length");
    return (Request){m, k, n, (size_t)m * 4, 0, sizeof(Scalar)};
#else
    if (m > 4194304) fail("invalid vector length");
    return (Request){m, k, n, (size_t)m * 4, (size_t)m * 4, (size_t)m * sizeof(Value)};
#endif
}

static void *allocate(size_t bytes) {
    void *result = malloc(bytes ? bytes : 4);
    if (!result) fail("host allocation");
    return result;
}

static uint32_t *input(const char *path, size_t bytes) {
    uint32_t *result = allocate(bytes);
    if (!bytes) return result;
    FILE *file = fopen(path, "rb");
    if (!file || fread(result, 1, bytes, file) != bytes || fgetc(file) != EOF || ferror(file) || fclose(file))
        fail("invalid matrix or vector input");
#if defined(MATRIX)
    for (size_t i = 0; i < bytes / 4; ++i)
        if (result[i] > 255) fail("matrix input is outside U8");
#endif
    return result;
}

static void on_cpu(Request r, const uint32_t *a, const uint32_t *b, void *out, uint32_t repeats) {
    uint64_t start = now();
    for (uint32_t i = 0; i < repeats; ++i) {
#if defined(MATRIX)
        cpu_multiply(a, b, out, r.m, r.k, r.n);
#elif defined(REDUCTION)
        (void)b;
        Scalar *result = out;
        uint64_t value = cpu_reduce(a, r.m, &result->status);
        result->low = (uint32_t)value;
        result->high = (uint32_t)(value >> 32);
#else
        cpu_sum(a, b, out, r.m);
#endif
    }
    fprintf(stderr, "MRG_TIMING\t0\t%" PRIu64 "\t0\t0\t0\n", now() - start);
}

#ifdef WITH_GPU
static void budget_check(const Job *job, uint64_t budget) {
    uint64_t bytes = job->input[0].allocation_bytes + job->input[1].allocation_bytes +
                     job->output.allocation_bytes + job->stage.allocation_bytes;
    if (bytes > budget) {
        fputs("Vulkan allocations exceed the memory budget\n", stderr);
        exit(78);
    }
}

static void on_gpu(Request r, const uint32_t *a, const uint32_t *b, void *out, uint32_t repeats,
                   const char *shader, const char *target, const char *gpu, uint32_t version, uint64_t budget) {
    uint64_t start = now();
    Device d = device_open(shader, target);
    if (strcmp(gpu, d.properties.deviceName) || version != d.properties.driverVersion) {
        device_close(&d);
        exit(77);
    }
#if defined(MATRIX)
    MatrixJob job = matrix_open(&d, (Shape){r.m, r.k, r.n});
    budget_check(&job.base, budget);
#elif defined(REDUCTION)
    (void)b;
    Reduction job = reduction_open(&d, r.m);
    budget_check(&job.base, budget);
#else
    Job job = job_open(&d, r.m, 128);
    budget_check(&job, budget);
#endif
    uint64_t setup = now() - start, total = 0, up = 0, kernel = 0, down = 0;
    for (uint32_t i = 0; i < repeats; ++i) {
#if defined(MATRIX)
        Sample s = matrix_run(&job, a, b, out);
#elif defined(REDUCTION)
        Sample s = reduction_run(&job, a, out);
#else
        Sample s = job_run(&job, a, b, out);
#endif
        total += s.total_ns;
        up += s.upload_ns;
        kernel += s.kernel_ns;
        down += s.download_ns;
    }
    fprintf(stderr, "MRG_TIMING\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\n",
            setup, total, up, kernel, down);
#if defined(MATRIX)
    matrix_close(&job);
#elif defined(REDUCTION)
    reduction_close(&job);
#else
    job_close(&job);
#endif
    device_close(&d);
}
#endif

int main(int argc, char **argv) {
    if (argc != 7 && argc != 12) fail("internal runner arguments");
    Request r = request((uint32_t)strtoul(argv[1], NULL, 10), (uint32_t)strtoul(argv[2], NULL, 10),
                        (uint32_t)strtoul(argv[3], NULL, 10));
    uint32_t repeats = (uint32_t)strtoul(argv[4], NULL, 10);
    if (!repeats || repeats > 64) fail("repeat limit");
    uint32_t *a = input(argv[5], r.left), *b = input(argv[6], r.right);
    void *out = allocate(r.output);
    if (argc == 7) {
        on_cpu(r, a, b, out, repeats);
    } else {
#ifdef WITH_GPU
        if (!r.m) fail("empty GPU request");
        on_gpu(r, a, b, out, repeats, argv[7], argv[8], argv[9],
               (uint32_t)strtoul(argv[10], NULL, 10), strtoull(argv[11], NULL, 10));
#else
        fail("CPU runner cannot dispatch GPU");
#endif
    }
    if (fwrite(out, 1, r.output, stdout) != r.output || fflush(stdout)) fail("output error");
    free(out);
    free(b);
    free(a);
    return 0;
}
