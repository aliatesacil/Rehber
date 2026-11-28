// Old application regressions mock the new hardware hooks; actual implementation
// is executed separately by u575_vitals_pins_gpio_test.cpp.
extern "C" bool Rehber_VitalsLedOff(){return true;}
extern "C" void Rehber_VitalsInvalidate(){}
