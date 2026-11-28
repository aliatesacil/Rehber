#pragma once
// Populate a LOCAL ConfigPrivate.h. Empty defaults compile but refuse all uploads.
#if __has_include("ConfigPrivate.h")
#include "ConfigPrivate.h"
#else
#define REHBER_APN ""
#define REHBER_URL ""
#define REHBER_TOKEN ""
#define REHBER_ROOT_CA ""
#endif
