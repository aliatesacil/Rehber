#pragma once
#include "LidMotion.h"
#include "LidCaptureSession.h"
// These are serialized foreground services, not READ/Android commands. Profile
// qualification requires physical measurements; no profile is enabled at boot.
extern "C" {
bool Rehber_LidConfigure(const rehber::lid::MotionProfile*);
bool Rehber_LidMove(float degrees);
void Rehber_LidStop(void);
bool Rehber_LidImageAllowed(void);
bool Rehber_LidCaptureConfigure(const rehber_v11::LidCaptureProfile*);
bool Rehber_LidCaptureBegin(void);
void Rehber_LidCaptureCancel(void);
// View exists only after final stable JPEG and reverse camera shutdown. Caller
// keeps the buffer readonly and stops using it before release or cancellation.
bool Rehber_LidCaptureImage(rehber_v11::LidImageView*);
bool Rehber_LidCaptureRelease(uint32_t ticket);
}
