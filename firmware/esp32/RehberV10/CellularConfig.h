#pragma once
// Optional local override. Never commit/package ConfigPrivate.h or credentials.
#if __has_include("ConfigPrivate.h")
#include "ConfigPrivate.h"
#endif
#ifndef REHBER_CELLULAR_APN
#define REHBER_CELLULAR_APN ""
#endif
#ifndef REHBER_OCR_HOST
#define REHBER_OCR_HOST ""
#endif
#ifndef REHBER_OCR_TOKEN
#define REHBER_OCR_TOKEN ""
#endif
#ifndef REHBER_OCR_CA_FILE
#define REHBER_OCR_CA_FILE "UFS:rhbca.pem"
#endif
#ifndef REHBER_OCR_CA_PEM
#define REHBER_OCR_CA_PEM ""
#endif
namespace rehber_v10 {
constexpr const char *cellularApn=REHBER_CELLULAR_APN;
constexpr const char *ocrHost=REHBER_OCR_HOST;
constexpr const char *ocrToken=REHBER_OCR_TOKEN;
constexpr const char *ocrCaFile=REHBER_OCR_CA_FILE;
constexpr const char *ocrCaPem=REHBER_OCR_CA_PEM;
}
