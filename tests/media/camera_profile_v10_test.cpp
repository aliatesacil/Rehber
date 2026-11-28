#include "../../firmware/esp32/RehberV10/Esp32Bringup.h"
#include "../../firmware/esp32/RehberV10/CameraSccb.h"
#include <driver/i2c_master.h>
#include <cassert>
#include <iostream>
extern "C" {
int SCCB_Use_Port(int); int SCCB_Probe(uint8_t);
uint8_t SCCB_Read(uint8_t,uint8_t); int SCCB_Write(uint8_t,uint8_t,uint8_t);
uint8_t SCCB_Read16(uint8_t,uint16_t); int SCCB_Write16(uint8_t,uint16_t,uint8_t);
uint16_t SCCB_Read_Addr16_Val16(uint8_t,uint16_t);
}
using namespace rehber_v10;
void begin(){assert(cameraSccbCleanup());failBusAt=-1;cameraSccbBeginRequest();assert(SCCB_Use_Port(0)==ESP_OK);lastBusTx.clear();}
int main(){int cases=0;
 begin();int calls=busCalls;
 for(uint8_t address:{uint8_t(0x74),uint8_t(0x6a),uint8_t(CameraBoardProfile::ov3660?0x30:0x3c)})
   assert(SCCB_Probe(address)==ESP_ERR_NOT_FOUND&&!cameraSccbFailed());
 assert(busCalls==calls);++cases;
 assert(SCCB_Probe(CameraBoardProfile::address)==ESP_OK);++cases;
 if constexpr(CameraBoardProfile::ov3660){
   for(uint16_t reg:{uint16_t(0x00ff),uint16_t(0x0100),uint16_t(0x300a),uint16_t(0xffff)}){
     begin();busRxValue=0x60;int old=combinedCalls;
     assert(SCCB_Read16(0x3c,reg)==0x60&&combinedCalls==old+1);
     assert((lastBusTx==std::vector<uint8_t>{uint8_t(reg>>8),uint8_t(reg)}));
     assert(SCCB_Write16(0x3c,reg,0xa5)==0);
     assert((lastBusTx==std::vector<uint8_t>{uint8_t(reg>>8),uint8_t(reg),0xa5}));++cases;
   }
   for(int kind=0;kind<4;++kind){begin();calls=busCalls;
     if(kind==0)assert(SCCB_Read(0x3c,0x0a)==0xff);
     if(kind==1)assert(SCCB_Write(0x3c,0xff,1)==-1);
     if(kind==2)assert(SCCB_Read16(0x30,0x300a)==0xff);
     if(kind==3)assert(SCCB_Read_Addr16_Val16(0x3c,0x300a)==0xffff);
     assert(cameraSccbFailed()&&busCalls==calls);++cases;
   }
   for(bool write:{false,true}){begin();failBusAt=busCalls+1;
     if(write)assert(SCCB_Write16(0x3c,0x3008,0)==-1);else assert(SCCB_Read16(0x3c,0x300a)==0xff);
     assert(cameraSccbFailed());calls=busCalls;
     assert(SCCB_Read16(0x3c,0x300b)==0xff&&busCalls==calls);++cases;
   }
   begin();cameraSccbCancel();calls=busCalls;
   assert(SCCB_Read16(0x3c,0x300a)==0xff&&SCCB_Write16(0x3c,0x3008,0)==-1&&busCalls==calls);++cases;
   {TwoWire w;BoardI2c b(w);uint8_t value=99;assert(!b.readCamera16(0x300a,value)&&w.calls==0);assert(b.begin());
    w.readValue=0x36;assert(b.readCamera16(0x300a,value)&&value==0x36&&w.address==0x3c&&!w.stops.back());
    assert((w.writes.back()==std::vector<uint8_t>{0x30,0x0a}));++cases;
    w.queuedLimit=1;assert(!b.readCamera16(0x300b,value)&&value==0x36&&w.stops.back());++cases;
    w.queuedLimit=2;w.receiveCount=0;CameraIdentity id;id.productHigh=99;
    assert(!readCameraIdentity(b,id)&&id.productHigh==99);++cases;
    w.receiveCount=1;w.failReceiveAt=w.calls+4;
    assert(!readCameraIdentity(b,id)&&id.productHigh==99);++cases;
   }
 }else{
   begin();calls=busCalls;assert(SCCB_Read16(0x30,0x300a)==0xff&&cameraSccbFailed()&&busCalls==calls);++cases;
   begin();assert(SCCB_Write(0x30,0xff,1)==0);assert((lastBusTx==std::vector<uint8_t>{0xff,1}));++cases;
   TwoWire w;BoardI2c b(w);assert(b.begin());uint8_t value=99;
   assert(!b.readCamera16(0x300a,value)&&value==99&&w.calls==0);++cases;
 }
 assert(cameraSccbCleanup()&&devices==0);
 std::cout<<cases<<" camera profile/SCCB byte-order and failure scenarios PASS; model "<<REHBER_CAMERA_MODEL<<"; HOST ONLY\n";
}
