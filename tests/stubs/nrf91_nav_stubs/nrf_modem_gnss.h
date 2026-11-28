#pragma once
#include <stdint.h>
#include <stddef.h>
#define NRF_MODEM_GNSS_EVT_PVT 1
#define NRF_MODEM_GNSS_DATA_PVT 1
#define NRF_MODEM_GNSS_PVT_FLAG_FIX_VALID 1
#define NRF_MODEM_GNSS_PVT_FLAG_LEAP_SECOND_VALID 2
#define NRF_MODEM_GNSS_PVT_FLAG_VELOCITY_VALID 32
#define NRF_MODEM_GNSS_MAX_SATELLITES 12
#define NRF_MODEM_GNSS_SV_FLAG_USED_IN_FIX 2
#define NRF_MODEM_GNSS_USE_CASE_MULTIPLE_HOT_START 1
#define NRF_MODEM_GNSS_PSM_DUTY_CYCLING_PERFORMANCE 1
struct nrf_modem_gnss_pvt_data_frame {
 double latitude,longitude; float accuracy,speed,speed_accuracy,heading,heading_accuracy;
 struct { uint16_t sv; uint8_t flags; } sv[12];
 struct { uint16_t year,ms; uint8_t month,day,hour,minute,seconds; } datetime;
 uint8_t flags;
};
int nrf_modem_gnss_read(void *,size_t,int);
int nrf_modem_gnss_stop(void);
int nrf_modem_gnss_start(void);
int nrf_modem_gnss_fix_interval_set(uint16_t);
int nrf_modem_gnss_fix_retry_set(uint16_t);
int nrf_modem_gnss_nmea_mask_set(uint16_t);
int nrf_modem_gnss_use_case_set(uint8_t);
int nrf_modem_gnss_power_mode_set(uint8_t);
int nrf_modem_gnss_event_handler_set(void (*)(int));
