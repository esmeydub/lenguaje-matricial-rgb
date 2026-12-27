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

static uint32_t *array(size_t count) {
    uint32_t *result = malloc(count * sizeof(*result));
    if (!result) fatal("matrix allocation");
    return result;
}

typedef struct {
    uint32_t *a, *b, *cpu, *gpu;
    size_t left, right, out;
} Matrices;

static Matrices matrices(Shape s) {
    size_t left = (size_t)s.rows * s.depth, right = (size_t)s.depth * s.cols;
    size_t out = (size_t)s.rows * s.cols;
    return (Matrices){array(left), array(right), array(out), array(out), left, right, out};
}

static void drop(Matrices x) {
    free(x.gpu);
    free(x.cpu);
    free(x.b);
    free(x.a);
}

static uint32_t random_word(uint32_t *state) {
    *state ^= *state << 13;
    *state ^= *state >> 17;
    *state ^= *state << 5;
    return *state;
}

static void dot(Matrices x, Shape s, uint32_t i, uint32_t j) {
    uint64_t expected = 0;
    for (uint32_t p = 0; p < s.depth; ++p)
        expected += (uint64_t)x.a[i * s.depth + p] * x.b[p * s.cols + j];
    if (x.gpu[i * s.cols + j] != expected) fatal("matrix differs from scalar reference");
}

static void verify(Matrices x, Shape s, uint32_t seed) {
    if (memcmp(x.cpu, x.gpu, x.out * sizeof(*x.cpu)))
        fatal("GPU matrix differs from optimized CPU");
    if ((uint64_t)x.out * s.depth <= 131072) {
        for (uint32_t i = 0; i < s.rows; ++i)
            for (uint32_t j = 0; j < s.cols; ++j) dot(x, s, i, j);
        return;
    }
    dot(x, s, 0, 0);
    dot(x, s, s.rows - 1, s.cols - 1);
    for (unsigned i = 0; i < 32; ++i) {
        uint32_t row = random_word(&seed) % s.rows;
        uint32_t col = random_word(&seed) % s.cols;
        dot(x, s, row, col);
    }
}

static void read_matrix(const char *path, uint32_t *values, size_t count) {
    FILE *file = fopen(path, "rb");
    if (!file || fread(values, sizeof(*values), count, file) != count ||
        fgetc(file) != EOF || ferror(file) || fclose(file)) fatal("invalid matrix byte length");
    for (size_t i = 0; i < count; ++i)
        if (values[i] > 255) fatal("matrix input is outside U8");
}

static void run_file(Device *d, Shape s, const char *left, const char *right) {
    Matrices x = matrices(s);
    read_matrix(left, x.a, x.left);
    read_matrix(right, x.b, x.right);
    MatrixJob job = matrix_open(d, s);
    matrix_run(&job, x.a, x.b, x.gpu);
    cpu_multiply(x.a, x.b, x.cpu, s.rows, s.depth, s.cols);
    verify(x, s, 163001);
    if (fwrite(x.gpu, sizeof(*x.gpu), x.out, stdout) != x.out || fflush(stdout)) fatal("write matrix");
    matrix_close(&job);
    drop(x);
}

static void sweep(Device *d, int bench) {
    const Shape tests[] = {{1,1,1}, {1,23,19}, {16,16,16}, {15,17,19}, {16,31,32}, {17,33,15},
                           {31,15,17}, {31,32,33}, {65,63,69}, {257,129,513}, {3,1024,21}, {1024,17,1024}};
    const Shape sizes[] = {{32,32,32}, {64,64,64}, {128,128,128}, {256,256,256},
                           {257,129,513}, {512,512,512}, {768,768,768}, {1024,1024,1024}};
    const Shape *selected = bench ? sizes : tests;
    unsigned count = bench ? sizeof(sizes) / sizeof(*sizes) : sizeof(tests) / sizeof(*tests);
    for (unsigned i = 0; i < count; ++i) {
        Shape s = selected[i];
        Matrices x = matrices(s);
        uint64_t start = now();
        MatrixJob m = matrix_open(d, s);
        uint64_t setup = now() - start;
        const Job *job = &m.base;
        printf("allocation\t%u\t%u\t%u\t%" PRIu64 "\t%" PRIu64 "\t%u\t%" PRIu64 "\n",
               s.rows, s.depth, s.cols, job->input[0].allocation_bytes + job->input[1].allocation_bytes +
               job->output.allocation_bytes, job->stage.allocation_bytes, job->stage.properties, setup);
        unsigned warmups = bench ? 5 : 0, samples = bench ? 21 : 4;
        for (unsigned j = 0; j < warmups + samples; ++j) {
            uint32_t seed = 163001u + i * 31 + j;
            for (size_t pos = 0; pos < x.left; ++pos)
                x.a[pos] = !bench && j < 2 ? (j == 0 ? 0 : 255) : random_word(&seed) & 255u;
            for (size_t pos = 0; pos < x.right; ++pos)
                x.b[pos] = !bench && j == 1 ? 255 : random_word(&seed) & 255u;
            Sample measured;
            if (j % 2 == 0) measured = matrix_run(&m, x.a, x.b, x.gpu);
            unsigned repeats = bench && s.rows <= 64 ? 16 : 1;
            start = now();
            for (unsigned r = 0; r < repeats; ++r) cpu_multiply(x.a, x.b, x.cpu, s.rows, s.depth, s.cols);
            uint64_t cpu = (now() - start) / repeats;
            if (j % 2 != 0) measured = matrix_run(&m, x.a, x.b, x.gpu);
            verify(x, s, seed);
            if (j >= warmups) printf("sample\t%u\t%u\t%u\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64
                "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\t%" PRIu64 "\n",
                s.rows, s.depth, s.cols, cpu, measured.upload_ns, measured.kernel_ns, measured.download_ns,
                measured.total_ns, measured.host_upload_ns, measured.submit_wait_ns, measured.host_download_ns);
        }
        matrix_close(&m);
        drop(x);
    }
}

static uint32_t extent(const char *arg) {
    char *end;
    unsigned long value = strtoul(arg, &end, 10);
    if (!value || value > MATRIX_LIMIT || *end) fatal("matrix extent");
    return (uint32_t)value;
}

int main(int argc, char **argv) {
    if (argc != 4 && argc != 9) fatal("internal matrix runner arguments");
    uint64_t start = now();
    Device device = device_open(argv[1], argv[3]);
    uint64_t setup = now() - start;
    if (argc == 9) {
        Shape s = {extent(argv[4]), extent(argv[5]), extent(argv[6])};
        run_file(&device, s, argv[7], argv[8]);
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
