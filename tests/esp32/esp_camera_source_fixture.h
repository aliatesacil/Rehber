#pragma once
#include "../firmware/esp32/RehberCameraBridge/CameraSource.h"
#include <thread>
#include <vector>
#include <cassert>
#include <iostream>
#include <chrono>
using namespace rehber::bridge;
struct Backend {
 struct Frame {const uint8_t* buf=nullptr;size_t len=0;unsigned width=0,height=0;bool jpeg=false;};
 std::vector<uint8_t> bytes;std::atomic<unsigned> now_{100},gets{0},puts{0},inits{0},deinits{0};std::atomic<bool> waitGet{false},insideGet{false};
 bool psram=true,initOK=true,sensor=true,deinitOK=true;unsigned failGet=0,advanceGet=0,bad=0;
 Backend(size_t n=513):bytes(n){for(size_t i=0;i<n;++i)bytes[i]=uint8_t(i*17);if(n>=4){bytes[0]=255;bytes[1]=216;bytes[n-2]=255;bytes[n-1]=217;}}
 bool psramReady()const{return psram;}uint32_t now()const{return now_.load();}void wake(){}void waitTick(){std::this_thread::yield();}
 bool init(const CameraPins&){++inits;return initOK;}bool sensorOk(){return sensor;}bool deinit(){++deinits;return deinitOK;}
 bool get(Frame& f){unsigned g=++gets;insideGet=true;while(waitGet.load())std::this_thread::yield();now_+=advanceGet;if(g==failGet)return false;f={bytes.data(),bytes.size(),1600,1200,true};if(g==3){if(bad==1)f.width=800;if(bad==2)f.height=600;if(bad==3)f.jpeg=false;if(bad==4)f.buf=nullptr;if(bad==5)f.len=imageLimit+1;if(bad==6)f.len=3;if(bad==7)bytes[1]=0;if(bad==8)bytes[bytes.size()-1]=0;}return true;}
 void put(Frame&){++puts;}
};
CameraPins pins(){CameraPins p;for(unsigned i=0;i<8;++i)p.data[i]=4+i;p.xclk=12;p.pclk=13;p.vsync=14;p.href=15;p.sda=16;p.scl=17;p.reset=18;p.pwdn=21;return p;}
Qualification qualified(){return {true,true,true,true};}
template<class F>void until(F f){auto end=std::chrono::steady_clock::now()+std::chrono::seconds(5);while(!f()){assert(std::chrono::steady_clock::now()<end);std::this_thread::yield();}}
