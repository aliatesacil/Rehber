#include "../../firmware/esp32/RehberV10/Esp32ModemPower.h"
#include <cassert>
#include <iostream>
using namespace rehber_v10;
int main(){int cases=0;TwoWire wire;BoardI2c bus(wire);assert(bus.begin());
 {adc_mock::reset();Esp32ModemPowerIo io(bus);uint16_t mv=999;assert(!io.railMillivolts(Rail::System,mv)&&mv==999);assert(io.begin()&&!io.begin()&&io.ready());assert(adc_mock::units==1&&adc_mock::calis==3);++cases;
 for(auto rail:{Rail::BeforeSwitch,Rail::Modem,Rail::System}){adc_mock::channels.clear();assert(io.railMillivolts(rail,mv)&&mv==3800);assert(adc_mock::channels==std::vector<int>(4,rail==Rail::BeforeSwitch?0:rail==Rail::Modem?1:3));++cases;}
 io.converterEnable(true);io.modemConnect(true);assert(levels[41]&&levels[42]);io.modemConnect(false);io.converterEnable(false);assert(!levels[41]&&!levels[42]);levels[47]=1;assert(io.switchPowerGood());levels[47]=0;assert(!io.switchPowerGood());++cases;
 task=reinterpret_cast<void*>(2);assert(!io.ready()&&!io.railMillivolts(Rail::System,mv));io.modemConnect(true);assert(!levels[41]&&!levels[42]);task=reinterpret_cast<void*>(1);assert(!io.ready());io.end();assert(!adc_mock::units&&!adc_mock::calis);++cases;}
 for(int f=1;f<=7;++f){adc_mock::reset();adc_mock::failAt=f;Esp32ModemPowerIo io(bus);assert(!io.begin()&&!io.ready());assert(!adc_mock::units&&!adc_mock::calis&&!levels[41]&&!levels[42]);++cases;}
 for(int f=1;f<=8;++f){adc_mock::reset();Esp32ModemPowerIo io(bus);assert(io.begin());adc_mock::failAt=adc_mock::calls+f;uint16_t mv=999;assert(!io.railMillivolts(Rail::System,mv)&&mv==999);io.end();++cases;}
 for(int raw:{-1,4095,4096}){adc_mock::reset();Esp32ModemPowerIo io(bus);assert(io.begin());adc_mock::raw=raw;uint16_t mv=999;assert(!io.railMillivolts(Rail::System,mv)&&mv==999);io.end();++cases;}
 for(int bad:{-1,3101}){adc_mock::reset();Esp32ModemPowerIo io(bus);assert(io.begin());adc_mock::mv=bad;uint16_t mv=999;assert(!io.railMillivolts(Rail::System,mv)&&mv==999);io.end();++cases;}
 for(int f=1;f<=5;++f){adc_mock::reset();levels[41]=levels[42]=1;gpio_mock::calls=0;gpio_mock::failAt=f;Esp32ModemPowerIo io(bus);assert(!io.begin()&&!io.ready());assert(!levels[41]&&!levels[42]);gpio_mock::failAt=0;io.end();++cases;}
 {adc_mock::reset();Esp32ModemPowerIo io(bus);assert(io.begin());io.converterEnable(true);gpio_mock::failAt=gpio_mock::calls+1;io.modemConnect(true);assert(!io.ready()&&!levels[41]&&!levels[42]);gpio_mock::failAt=0;io.end();++cases;}
 std::cout<<cases<<" ESP32 modem ADC/power adapter scenarios PASS; mocked calibration/GPIO/I2C only\n";
}
