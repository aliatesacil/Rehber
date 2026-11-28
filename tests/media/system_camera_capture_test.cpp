#include "SystemCameraCapture.h"
#include "SystemCameraSignals.h"
#include <driver/i2c_master.h>
#include <cassert>
#include <iostream>
extern "C" {uint8_t SCCB_Read(uint8_t,uint8_t);int SCCB_Probe(uint8_t);uint8_t SCCB_Read16(uint8_t,uint16_t);}
using namespace rehber_v10;
void reset(){cameraSensorAvailable=true;cameraSensor.id.PID=CameraBoardProfile::productId;assert(devices==0&&liveAllocations==0);busCalls=0;failBusAt=-1;removeFail=false;initResult=cleanupResult=getCount=returnCount=deinitCount=0;nullFrame=false;frameHook={};allocationFails=false;frame={sample,6,1600,1200,1};}
int main(){int cases=0;
 {reset();SystemCameraCapture c;assert(!c.request());assert(c.beginWorker());assert(c.request()&&c.busy());assert(!c.request());assert(c.jpeg()==nullptr&&c.bytes()==0);c.release();assert(c.busy());runWorkerStep();assert(c.result()==CaptureResult::Ok&&c.bytes()==6&&c.jpeg()!=sample);assert(getCount==3&&returnCount==3&&devices==0);assert(lastConfig.pin_xclk==-1&&lastConfig.pin_sccb_sda==-1&&lastConfig.pin_reset==-1&&lastConfig.pin_pwdn==-1);assert(lastConfig.pin_d0==15&&lastConfig.pin_d7==35&&lastConfig.pin_pclk==12);c.release();++cases;}
 for(int scenario=0;scenario<8;++scenario){reset();SystemCameraCapture c;c.beginWorker();
  if(scenario==0)initResult=ESP_FAIL;
  if(scenario==1)nullFrame=true;
  if(scenario==2)allocationFails=true;
  if(scenario==3)frame.len=3;
  if(scenario==4)frame.len=SystemCameraCapture::maximumJpeg+1;
  if(scenario==5)frame.buf=nullptr;
  if(scenario==6)frame.width=800;
  if(scenario==7)frame.format=2;
  assert(c.request());runWorkerStep();assert(c.result()!=CaptureResult::Ok&&c.bytes()==0&&c.jpeg()==nullptr&&devices==0);c.release();++cases;}
 {reset();SystemCameraCapture c;c.beginWorker();c.request();frameHook=[&](){c.cancel();};runWorkerStep();assert(c.result()==CaptureResult::Cancelled&&c.bytes()==0&&returnCount==1);c.release();++cases;}
 {reset();SystemCameraCapture c;c.beginWorker();c.request();c.cancel();runWorkerStep();assert(c.result()==CaptureResult::Cancelled&&getCount==0);c.release();++cases;}
 {reset();SystemCameraCapture c;c.beginWorker();c.request();cleanupResult=ESP_FAIL;runWorkerStep();assert(c.result()==CaptureResult::Cleanup&&!c.request());c.release();++cases;}
 for(int at=1;at<=3;++at){reset();SystemCameraCapture c;c.beginWorker();failBusAt=at;c.request();runWorkerStep();assert(c.result()==CaptureResult::Bus&&c.bytes()==0);c.release();++cases;}
 {reset();cameraSccbBeginRequest();assert(SCCB_Use_Port(0)==0);assert(SCCB_Probe(0x74)==ESP_ERR_NOT_FOUND&&!cameraSccbFailed());if constexpr(CameraBoardProfile::ov3660){assert(SCCB_Read16(0x3c,0x300a)==0x26);assert(SCCB_Read(0x3c,10)==0xff&&cameraSccbFailed());}else{assert(SCCB_Read(0x30,10)==0x26);assert(SCCB_Read16(0x30,10)==0xff&&cameraSccbFailed());}assert(cameraSccbCleanup());++cases;}
 {reset();cameraSccbBeginRequest();assert(SCCB_Use_Port(0)==0);failBusAt=busCalls+(CameraBoardProfile::ov3660?1:2);const auto value=CameraBoardProfile::ov3660?SCCB_Read16(0x3c,0x300a):SCCB_Read(0x30,10);assert(value==0xff&&cameraSccbFailed());assert(cameraSccbCleanup());++cases;}
 {reset();SystemCameraCapture c;c.beginWorker();c.request();removeFail=true;runWorkerStep();assert(c.result()==CaptureResult::Bus&&!c.request());c.release();removeFail=false;assert(cameraSccbCleanup());++cases;}
 {reset();SystemCameraCapture c;c.beginWorker();c.request();runWorkerStep();assert(c.bytes()==6);assert(c.request()&&liveAllocations==0);nullFrame=true;runWorkerStep();assert(c.bytes()==0&&c.jpeg()==nullptr);c.release();++cases;}
 {reset();SystemCameraCapture c;c.beginWorker();rehber_v11::SystemCameraSignals signals(c);assert(signals.startClock(20000000));c.request();assert(!signals.quiesce()&&!attached&&cameraSccbCancelled());runWorkerStep();assert(c.result()==CaptureResult::Cancelled);assert(signals.quiesce());c.release();++cases;}
 for(int scenario=0;scenario<2;++scenario){reset();SystemCameraCapture c;c.beginWorker();if(scenario==0)cameraSensorAvailable=false;else cameraSensor.id.PID=0x5640;c.request();runWorkerStep();assert(c.result()==CaptureResult::Init&&getCount==0&&c.bytes()==0&&devices==0);c.release();++cases;}
 {reset();SystemCameraCapture c;assert(c.quiescent());c.beginWorker();assert(!c.beginWorker());c.request();assert(!c.quiescent());c.cancel();cleanupResult=ESP_FAIL;runWorkerStep();assert(c.result()==CaptureResult::Cancelled&&!c.quiescent()&&c.poisoned());c.release();assert(!c.quiescent()&&!c.request());++cases;}
 {reset();SystemCameraCapture c;c.beginWorker();initResult=ESP_FAIL;cleanupResult=ESP_FAIL;c.request();runWorkerStep();assert(!c.quiescent()&&c.poisoned()&&!c.request());c.release();++cases;}
 reset();assert(pullupEnabledPins.empty());std::cout<<cases<<" capture/SCCB scenarios PASS; deterministic worker and mocked SDK, no camera hardware\n";
}
