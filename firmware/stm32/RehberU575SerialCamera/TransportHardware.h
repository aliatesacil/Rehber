#ifndef REHBER_U575_TRANSPORT_HARDWARE_H
#define REHBER_U575_TRANSPORT_HARDWARE_H
#include <stddef.h>
#include <stdbool.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
enum RehberEndpoint {REHBER_EP_BUCK,REHBER_EP_MAIN,REHBER_EP_IOX_RESET,REHBER_EP_MAIN_PG};
/* One foreground owner, no destructor changes rails. All timeout values bounded. */
bool Rehber_TransportBegin(void);
uint32_t Rehber_TransportNow(void);
bool Rehber_EndpointOutput(enum RehberEndpoint,bool);
bool Rehber_EndpointInput(enum RehberEndpoint,bool*);
bool Rehber_RegisterWrite(uint8_t,uint8_t,uint8_t);
bool Rehber_RegisterRead(uint8_t,uint8_t,uint8_t*);
bool Rehber_RailMillivolts(unsigned,uint16_t*);
bool Rehber_UartLow(void);
bool Rehber_UartBegin(void);
bool Rehber_UartClearRx(void);
int Rehber_UartTransmit(const uint8_t*,size_t);
int Rehber_UartReceive(uint8_t*,size_t);
// Restricted boot park for the two added input sensors, foreground only.
bool Rehber_InputHallParkBusReady(void);
bool Rehber_InputHallParkRead(uint8_t address,uint8_t reg,uint8_t*,unsigned count);
bool Rehber_InputHallParkWrite(uint8_t address,uint8_t reg,uint8_t value);
bool Rehber_InputRawAuthorize(bool enabled);
bool Rehber_InputRawBusReady(void);
bool Rehber_InputRawRead(uint8_t address,uint8_t reg,uint8_t*,unsigned count);
bool Rehber_InputRawWrite(uint8_t address,uint8_t reg,uint8_t value);
#ifdef __cplusplus
}
#endif
#endif
