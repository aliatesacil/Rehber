#include "LidPinContract.h"
extern "C" float Rehber_LidRailFromAdcCompileCheck(float voltage){return voltage/rehber::lid::board::railAdcGain;}
extern "C" float Rehber_LidCurrentFromAdcCompileCheck(float voltage){return voltage/rehber::lid::board::currentAdcVPerA;}
