#pragma once
#include <cstdint>
#include <cstddef>
// MAX30101 integrated PPG sensor (v60 health choice), SpO2 mode: red (LED1) + IR (LED2),
// 100 samples/s, 411 us pulses, 18-bit ADC, 4096 nA range. Register map per the MAX30101
// datasheet (Analog Devices); the board's I2C bus is the existing health bus.
namespace rehber::health {
struct Max30101Bus {
 virtual ~Max30101Bus()=default;
 virtual bool write(uint8_t reg,const uint8_t* data,size_t n)=0;
 virtual bool read(uint8_t reg,uint8_t* data,size_t n)=0;
 virtual void delayMs(uint32_t ms)=0;
};
struct PpgSample{uint32_t red=0,ir=0;};
enum class Max30101Fault:uint8_t {None,Bus,Identity,ResetTimeout,Overflow};
class Max30101 {
 Max30101Bus& bus_;Max30101Fault fault_=Max30101Fault::None;uint8_t lost_=0;
 bool w(uint8_t r,uint8_t v){if(bus_.write(r,&v,1))return true;fault_=Max30101Fault::Bus;return false;}
 bool rd(uint8_t r,uint8_t& v){if(bus_.read(r,&v,1))return true;fault_=Max30101Fault::Bus;return false;}
 public:
 static constexpr uint8_t address=0x57,partId=0x15;
 enum Reg:uint8_t {IntStatus1=0x00,IntEnable1=0x02,FifoWrPtr=0x04,OvfCounter=0x05,FifoRdPtr=0x06,FifoData=0x07,
  FifoConfig=0x08,ModeConfig=0x09,Spo2Config=0x0A,Led1Pa=0x0C,Led2Pa=0x0D,Led3Pa=0x0E,PartId=0xFF};
 static constexpr uint8_t modeSpo2=0x03,modeReset=0x40,modeShutdown=0x80;
 static constexpr uint8_t fifoConfig=0x1F;   // SMP_AVE=1, rollover on, almost-full at 17 free
 static constexpr uint8_t spo2Config=0x27;   // ADC_RGE 4096 nA, 100 sps, 411 us (18 bit)
 static constexpr uint8_t ledCurrent=0x24;   // ~7.2 mA red and IR (adjusted later by AGC)
 explicit Max30101(Max30101Bus& b):bus_(b){}
 Max30101Fault fault()const{return fault_;}
 uint8_t lostSamples()const{return lost_;}
 bool begin(){
  uint8_t id=0;if(!rd(PartId,id))return false;
  if(id!=partId){fault_=Max30101Fault::Identity;return false;}
  if(!w(ModeConfig,modeReset))return false;
  for(int i=0;i<10;i++){bus_.delayMs(1);uint8_t m=0;if(!rd(ModeConfig,m))return false;if(!(m&modeReset))goto ready;}
  fault_=Max30101Fault::ResetTimeout;return false;
  ready:
  return w(FifoWrPtr,0)&&w(OvfCounter,0)&&w(FifoRdPtr,0)&&w(FifoConfig,fifoConfig)&&w(Spo2Config,spo2Config)&&
   w(Led1Pa,ledCurrent)&&w(Led2Pa,ledCurrent)&&w(ModeConfig,modeSpo2);}
 bool setLedCurrents(uint8_t red,uint8_t ir){return w(Led1Pa,red)&&w(Led2Pa,ir);}
 bool shutdown(){return w(ModeConfig,modeShutdown|modeSpo2);}
 // Reads up to max samples from the 32-deep FIFO; returns the count (0 on error).
 size_t readFifo(PpgSample* out,size_t max){
  uint8_t wr=0,rp=0,ovf=0;if(!rd(FifoWrPtr,wr)||!rd(OvfCounter,ovf)||!rd(FifoRdPtr,rp))return 0;
  lost_=ovf&0x1F;if(lost_)fault_=Max30101Fault::Overflow;
  size_t n=size_t((wr-rp)&0x1F);if(n==0&&lost_)n=32;if(n>max)n=max;
  for(size_t i=0;i<n;i++){uint8_t b[6];if(!bus_.read(FifoData,b,6)){fault_=Max30101Fault::Bus;return i;}
   out[i].red=((uint32_t(b[0])<<16)|(uint32_t(b[1])<<8)|b[2])&0x3FFFF;
   out[i].ir=((uint32_t(b[3])<<16)|(uint32_t(b[4])<<8)|b[5])&0x3FFFF;}
  return n;}
};
}
