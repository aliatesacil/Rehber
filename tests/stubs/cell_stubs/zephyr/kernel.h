#pragma once
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
#define K_MSEC(x) (x)
int64_t k_uptime_get(void);
void k_sleep(int);
