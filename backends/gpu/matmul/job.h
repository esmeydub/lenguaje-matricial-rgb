#pragma once

#include "../runtime.h"

#define SIDE 16u
#define MATRIX_LIMIT 1024u

typedef struct {
    uint32_t rows, depth, cols;
} Shape;

typedef struct {
    Job base;
    VkDeviceSize left_bytes, right_bytes;
} MatrixJob;

MatrixJob matrix_open(Device *device, Shape shape);
Sample matrix_run(MatrixJob *matrix, const uint32_t *left, const uint32_t *right, uint32_t *result);
void matrix_close(MatrixJob *matrix);
void cpu_multiply(const uint32_t *a, const uint32_t *b, uint32_t *c, uint32_t m, uint32_t k, uint32_t n);
