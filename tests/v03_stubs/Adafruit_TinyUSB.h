#pragma once
#include "Arduino.h"
struct UsbMock {bool mounted(){return mockUsb;}};
inline UsbMock TinyUSBDevice;
