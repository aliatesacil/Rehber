#pragma once
#include "LidCaptureSession.h"
extern "C" {
bool Rehber_ReadBusy(void);
// Sole foreground consumer. Stop using view.data BEFORE FinishImage. STOP/cable
// invalidates the read operation but cannot free/reuse bytes still borrowed.
bool Rehber_ReadBorrowImage(rehber_v11::LidImageView*);
bool Rehber_ReadImageCancelled(uint32_t ticket);
bool Rehber_ReadFinishImage(uint32_t ticket);
}
