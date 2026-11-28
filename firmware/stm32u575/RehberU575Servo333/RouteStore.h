#pragma once
#include "RouteGuidance.h"
namespace rehber_v10 {
enum class StoreResult { Ok, Missing, Corrupt, IoError };
class RouteStorageIo {
 public:
  virtual ~RouteStorageIo()=default;
  // Always bounded. A missing key differs from a failed read or oversize value.
  virtual StoreResult read(uint8_t *out,size_t capacity,size_t &size)=0;
  virtual bool writeCommitted(const uint8_t *bytes,size_t size)=0;
};
class RouteStore {
 public:
  explicit RouteStore(RouteStorageIo &io):io_(io){}
  StoreResult restore(RouteGuidance &route){
    route.stop();size_t size=0;
    const StoreResult result=io_.read(check_,sizeof(check_),size);
    if(result!=StoreResult::Ok)return result;
    return size<=sizeof(check_) && route.load(check_,size)?StoreResult::Ok:StoreResult::Corrupt;
  }
  bool save(const uint8_t *bytes,size_t size){
    if(!RouteGuidance::validate(bytes,size))return false;
    if(!io_.writeCommitted(bytes,size))return false;
    size_t readSize=0;
    return io_.read(check_,sizeof(check_),readSize)==StoreResult::Ok && readSize==size &&
      memcmp(bytes,check_,size)==0 && RouteGuidance::validate(check_,readSize);
  }
 private:
  RouteStorageIo &io_;uint8_t check_[MAX_ROUTE_BYTES]={};
};
}
