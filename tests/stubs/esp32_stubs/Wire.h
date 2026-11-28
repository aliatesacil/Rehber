#pragma once
#include "Arduino.h"
#include <vector>
class TwoWire {
 public:
  bool beginOk=true;uint16_t timeout=0;int queuedLimit=128,endError=0,receiveCount=1,readValue=0;
  int calls=0,failReceiveAt=-1;uint8_t address=0;std::vector<uint8_t> tx;
  std::vector<bool> stops;std::vector<std::vector<uint8_t>> writes;
  bool begin(int sda,int scl,uint32_t hz){return beginOk&&sda==5&&scl==6&&hz==100000;}
  void setTimeOut(uint16_t v){timeout=v;}
  void beginTransmission(uint8_t a){address=a;tx.clear();++calls;}
  size_t write(uint8_t v){if(int(tx.size())>=queuedLimit)return 0;tx.push_back(v);return 1;}
  size_t write(const uint8_t *d,size_t n){size_t count=0;while(count<n&&write(d[count]))++count;return count;}
  uint8_t endTransmission(bool stop){stops.push_back(stop);writes.push_back(tx);return endError;}
  size_t requestFrom(uint8_t,size_t,bool){++calls;return calls==failReceiveAt?0:receiveCount;}
  int read(){return readValue;}
};
