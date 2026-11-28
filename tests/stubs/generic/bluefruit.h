#pragma once
#include "Arduino.h"
constexpr int CHR_PROPS_WRITE=1,CHR_PROPS_READ=2,CHR_PROPS_NOTIFY=4,SECMODE_NO_ACCESS=0,SECMODE_ENC_NO_MITM=1,BLE_GAP_ADV_FLAGS_LE_ONLY_GENERAL_DISC_MODE=1;
struct BLEConnection {bool secured(){return true;}};
struct BLEService {explicit BLEService(const uint8_t*){}void begin(){}};
struct BLECharacteristic {
 explicit BLECharacteristic(const uint8_t*){}
 std::vector<uint8_t> last;
 void setProperties(int){}void setPermission(int,int){}void setFixedLen(int){}void begin(){}
 template<class F>void setWriteCallback(F){}
 void write(const uint8_t* p,size_t n){last.assign(p,p+n);}
 void notify(const uint8_t*,size_t){}
};
struct MockBle {
 bool connectedFlag=false;BLEConnection connection;
 struct SecurityType{void setIOCaps(bool,bool,bool){}}Security;
 struct Peripheral{
  template<class F>void setConnectCallback(F){}template<class F>void setDisconnectCallback(F){}
  void setConnIntervalMS(int,int){}void setConnSlaveLatency(int){}
 }Periph;
 struct AdvertisingType{
  void addFlags(int){}void addService(BLEService&){}void restartOnDisconnect(bool){}
  void setInterval(int,int){}void setFastTimeout(int){}void start(int){}
 }Advertising;
 struct Scan{void addName(){}}ScanResponse;
 void begin(int,int){}void setName(const char*){}void setTxPower(int){}
 bool connected(){return connectedFlag;}BLEConnection* Connection(uint16_t){return &connection;}
};
inline MockBle Bluefruit;
