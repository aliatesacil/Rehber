#pragma once
#include <stdbool.h>
#ifdef __cplusplus
extern "C" {
#endif
// Exactly one foreground startup before clocks/transport; never a live reset API.
bool Rehber_BoardStartupOff(void);
bool Rehber_BoardStartupReady(void);
#ifdef __cplusplus
}
#endif
