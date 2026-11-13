#ifndef REHBER_U575_MOTOR_HARDWARE_H
#define REHBER_U575_MOTOR_HARDWARE_H
#include <stdbool.h>
#ifdef __cplusplus
extern "C" {
#endif
bool Rehber_MotorBegin(void);
bool Rehber_MotorsAllOff(void);
bool Rehber_MotorDrive(unsigned side);
#ifdef __cplusplus
}
#endif
#endif
