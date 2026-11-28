#ifndef REHBER_U575_NAVIGATION_SERVICE_H
#define REHBER_U575_NAVIGATION_SERVICE_H
#include <stddef.h>
#include <stdbool.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Foreground loop owner only, never ISR/concurrent/debugger calls while running.
 * No USB driver/persistence is supplied by this entry point. RAM route is lost at reset.
 */
bool Rehber_LoadRouteRam(const uint8_t* bytes,size_t size);
#ifdef __cplusplus
}
#endif
#endif
