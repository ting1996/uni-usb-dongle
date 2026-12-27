#ifndef TEST_CODEC_STUBS_FREERTOS_H
#define TEST_CODEC_STUBS_FREERTOS_H

#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>

static inline void *pvPortMalloc(size_t size)
{
    return malloc(size);
}

static inline void vPortFree(void *ptr)
{
    free(ptr);
}

#endif
