#pragma once
#include "../../sensors/Tmag3001Pair.h"
extern "C" bool Rehber_InputRawRequest();
extern "C" void Rehber_InputRawCancel();
extern "C" bool Rehber_InputRawTake(rehber::sensor::TmagRawPair* out);
