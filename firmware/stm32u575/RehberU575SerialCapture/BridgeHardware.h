#pragma once
#include <stdint.h>
#include <stdbool.h>
#ifdef __cplusplus
extern "C" {
#endif
typedef struct {uint32_t at;bool powerHigh,requestHigh,ready,faultN,uartQuiet;} BridgePins;
typedef struct {uint32_t startedAt,publishedAt;uint16_t referenceBefore,bridge,host,referenceAfter,factory14;} BridgeAdcRaw;
bool Rehber_BridgePinsBegin(void);
bool Rehber_BridgePinsReady(void);
bool Rehber_BridgeReadPins(BridgePins*);
bool Rehber_BridgeOutput(unsigned output,bool high); /* 0=ON PC6,1=MR PC7 */
bool Rehber_BridgeCommandAuthorized(void); /* private coordinator scope */
bool Rehber_BridgeMonitorAllow(void); /* existing application ownership gate */
bool Rehber_BridgeAdcSnapshot(BridgeAdcRaw*);
#ifdef __cplusplus
}
#endif
#ifdef __cplusplus
struct BridgeCalibration;
namespace rehber::camera {struct PowerQualification;}
extern "C" {
// Manual commissioning only. No measured profile/coefficients shipped.
bool Rehber_BridgeConfigure(const BridgeCalibration*,const rehber::camera::PowerQualification*);
bool Rehber_BridgeClearFault(void);
bool Rehber_BridgeRequestOn(void);
void Rehber_BridgeCancel(void);
void Rehber_BridgeRetryShutdown(void);
}
#endif
