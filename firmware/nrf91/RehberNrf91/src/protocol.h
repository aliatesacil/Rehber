#ifndef REHBER_NRF_PROTOCOL_H
#define REHBER_NRF_PROTOCOL_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#define RG_LINE_CAP 64
#define RG_MAX_FIX_AGE_MS 3000
/* Replies only to a complete bounded ASCII command. No generic AT passthrough. */
enum rg_command { RG_NONE, RG_INVALID, RG_PING, RG_MODEL, RG_VERSION,
                  RG_GNSS_ON, RG_GNSS_OFF, RG_GNSS_QUERY };
struct rg_line { char text[RG_LINE_CAP]; size_t length; bool discard; };
enum rg_command rg_feed(struct rg_line *line, unsigned char byte);
struct rg_fix {
 double latitude, longitude; float accuracy;
 uint16_t year, ms; uint8_t month, day, hour, minute, second;
 bool valid, utc_valid;
 int64_t received_ms;
};
/* Accuracy is modem-estimated 2D 1-sigma, never a guaranteed error bound. */
int rg_format_fix(char *out, size_t capacity, const struct rg_fix *fix,
                  bool running, bool have_fix, int64_t now_ms);
#endif
