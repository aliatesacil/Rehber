#include "../../firmware/stm32u575/RehberU575ClutchFeedback/Stm32LidIo.h"
#include <cassert>
#include <cstdio>
static uint32_t tick=100;static bool feedback=false;static float input=6;static uint32_t acquired=95;
static unsigned calls=0,reads=0;
extern "C" uint32_t Rehber_TransportNow(){return tick;}
extern "C" bool Rehber_LidRegisterRead(uint8_t,uint8_t*,unsigned){return false;}
extern "C" bool Rehber_LidRegisterWrite(uint8_t,uint8_t){return false;}
extern "C" bool Rehber_LidTransportAuthorize(bool){return true;}
extern "C" bool Rehber_LidHardwareQuiet(){return true;}
extern "C" bool Rehber_LidHardwareCut(){return true;}
extern "C" bool Rehber_LidHardwareOutput(RehberLidOutput,bool){return true;}
extern "C" bool Rehber_LidHardwareInput(RehberLidInput i,bool* v){*v=i==LID_EDGE||i==LID_STOP_RELEASED;return true;}
extern "C" bool Rehber_LidPwmBegin(const RehberLidPwmProfile*,uint16_t){return true;}
extern "C" bool Rehber_LidPwmPulse(uint16_t){return true;}
extern "C" bool Rehber_LidPwmHealthy(){return true;}
extern "C" bool Rehber_LidElectricalRead(RehberLidElectrical* e){*e={0,0,0,tick};return true;}
extern "C" bool Rehber_LidSliderRead(float* mm,uint32_t* at){reads++;if(!feedback)return false;*mm=input;*at=acquired;return true;}
struct Owner {
 bool active=false,safe=true;
 bool cameraAcquire(){active=true;return true;}
 bool cameraRelease(){active=false;return true;}
 bool cameraLeaseActive()const{return active;}
 bool cameraPeripheralsSafe()const{return safe;}
 void cameraPeripheralFault(){}
};
#define CHECK(v) do{++calls;assert(v);}while(0)
int main(){
 Owner owner;rehber::lid::Stm32LidIo<Owner> io(owner);rehber::lid::MotionSample s;
 CHECK(io.acquire());CHECK(io.sample(s,false));CHECK(s.valid&&!s.slider.valid);CHECK(s.slider.mm==0&&s.slider.at==0);
 feedback=true;CHECK(io.sample(s,true));CHECK(s.slider.valid&&s.slider.mm==6&&s.slider.at==95);CHECK(s.electrical.at==100);
 // The adapter preserves acquisition time. It never rewrites it to NOW.
 tick=200;CHECK(io.sample(s,false));CHECK(s.slider.at==95&&s.slider.mm==6);
 input=1.25f;acquired=198;CHECK(io.sample(s,false));CHECK(s.slider.mm==1.25f&&s.slider.at==198);
 feedback=false;CHECK(io.sample(s,false));CHECK(!s.slider.valid&&s.slider.mm==0&&s.slider.at==0);
 owner.active=false;CHECK(!io.sample(s,false));owner.active=true;owner.safe=false;CHECK(!io.sample(s,false));owner.safe=true;
 CHECK(io.release());CHECK(reads==5);
 std::printf("{\"scenarios\":8,\"assertions\":%u,\"actual_adapter_executed\":true,\"physical_provider_mocked\":true}\n",calls);
}
