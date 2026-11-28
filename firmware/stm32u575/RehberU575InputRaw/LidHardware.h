#pragma once
#include <stdbool.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
typedef struct {uint16_t period_us,pulse_zero_us,pulse_nine_us;bool verified;} RehberLidPwmProfile;
enum RehberLidOutput {LID_REG,LID_RUN,LID_ARM,LID_HEARTBEAT,LID_ADC_ENABLE};
enum RehberLidInput {LID_HEALTH,LID_Q,LID_EDGE,LID_STOP_RELEASED};
typedef struct {uint16_t current_mA,reg_mV,post_mV;uint32_t at;} RehberLidElectrical;
bool Rehber_LidHardwareBegin(void);
bool Rehber_LidHardwareOutput(enum RehberLidOutput,bool);
bool Rehber_LidHardwareInput(enum RehberLidInput,bool*);
bool Rehber_LidPwmBegin(const RehberLidPwmProfile*,uint16_t pulse_us);
bool Rehber_LidPwmPulse(uint16_t pulse_us);
bool Rehber_LidPwmHealthy(void);
bool Rehber_LidHardwareCut(void);
bool Rehber_LidHardwareQuiet(void);
// Sole transport owner, foreground only. No private I2C1 or ADC1 instance.
bool Rehber_LidTransportAuthorize(bool);
bool Rehber_LidRegisterRead(uint8_t,uint8_t*,unsigned);
bool Rehber_LidRegisterWrite(uint8_t,uint8_t);
bool Rehber_LidElectricalRead(RehberLidElectrical*);
// Cached independent slider sensor observation; absent provider returns false.
bool Rehber_LidSliderRead(float* millimetres,uint32_t* acquiredAt);
#ifdef __cplusplus
}
#endif
