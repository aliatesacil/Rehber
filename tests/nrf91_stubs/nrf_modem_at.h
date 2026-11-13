#pragma once
#include <stddef.h>
int nrf_modem_at_printf(const char *,...);
int nrf_modem_at_cmd(char *,size_t,const char *,...);
