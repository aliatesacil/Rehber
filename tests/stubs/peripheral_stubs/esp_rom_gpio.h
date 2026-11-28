#pragma once
#include <vector>
#include <cassert>
inline std::vector<int> detachedPins;
inline void esp_rom_gpio_connect_out_signal(int pin,int signal,bool invert,bool oen){assert(signal==256&&!invert&&!oen);detachedPins.push_back(pin);}
