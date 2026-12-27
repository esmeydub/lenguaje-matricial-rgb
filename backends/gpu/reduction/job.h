#pragma once

#include "../runtime.h"

#define REDUCE_GROUP 256u
#define REDUCE_MAX_COUNT 4194304u

typedef struct {
    uint32_t low, high, status;
} Scalar;

typedef struct {
    Job base;
    uint32_t groups;
} Reduction;

Reduction reduction_open(Device *device, uint32_t count);
Sample reduction_run(Reduction *reduction, const uint32_t *input, Scalar *result);
void reduction_close(Reduction *reduction);
uint64_t cpu_reduce(const uint32_t *input, uint32_t count, uint32_t *status);
