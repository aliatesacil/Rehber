#pragma once
#include <stdint.h>
#include <stddef.h>
namespace rehber {
constexpr uint8_t VERSION = 1;
enum Command : uint8_t { HEARTBEAT=0, LEFT=1, RIGHT=2, STRAIGHT=3, ARRIVED=4, STOP=5, FIND=6, STOP_ALL=7 };
constexpr uint8_t WAIT_FIX=8; // local-only, six short left pulses, never a direction cue
enum Event : uint8_t { STATUS=0, ACK=1, READ=2, REPEAT=3, STOPPED=4, LINK_LOST=5, LOW_BATTERY=6 };
inline uint8_t checksum(const uint8_t* p, size_t n) {
  uint8_t c=0xA5; for(size_t i=0;i<n;i++) c^=p[i]; return c;
}
inline bool valid(const uint8_t* p,size_t n) {
  return n==4 && p[0]==VERSION && p[1]<=STOP_ALL && p[3]==checksum(p,3);
}
// Cooperative, bounded motor scheduler. All timing comparisons tolerate millis wrap.
class Haptics {
 public:
  uint8_t mask=0;
  void stop() { active=false; mask=0; }
  void start(uint8_t cmd,uint32_t now) {
    stop(); command=cmd; started=now;
    active=cmd>=LEFT && cmd<=WAIT_FIX && cmd!=STOP && cmd!=STOP_ALL;
    tick(now);
  }
  void tick(uint32_t now) {
    if(!active) { mask=0; return; }
    uint32_t t=now-started;
    // Never run both motors simultaneously: lower inrush and distinguishable cues.
    switch(command) {
      case LEFT: mask=t<220?1:0; if(t>=220) stop(); break;
      case RIGHT: mask=t<220?2:0; if(t>=220) stop(); break;
      case STRAIGHT: mask=t<100?1:(t>=180&&t<280?2:0); if(t>=280) stop(); break;
      case WAIT_FIX: mask=(t<1200 && t%200<70)?1:0; if(t>=1200)stop();break;
      case ARRIVED: case FIND: {
        uint32_t period=t%600;
        mask=period<150?1:(period>=250&&period<400?2:0);
        if(t>=1800) stop();
        break;
      }
      default: stop();
    }
  }
 private:
  bool active=false; uint8_t command=STOP; uint32_t started=0;
};
class Controller {
 public:
  Haptics haptic;
  bool connected=false, permitted=true, timedOut=false;
  uint32_t lastPacket=0, lastCue=0;
  bool accept(const uint8_t* p,size_t n,uint32_t now) {
    if(!connected || !valid(p,n)) return false;
    // Duplicate packets neither retrigger a cue nor extend the safety lease.
    if(haveSeq && p[2]==lastSeq) return false;
    lastSeq=p[2]; haveSeq=true; lastPacket=now; timedOut=false;
    if(p[1]==STOP || p[1]==STOP_ALL) { haptic.stop(); return true; }
    if(p[1]==HEARTBEAT) return true;
    if(!permitted) return false;
    // Rate limit excessive requests. Heartbeats remain independent.
    if(haveCue && uint32_t(now-lastCue)<2000) return false;
    lastCue=now; haveCue=true; haptic.start(p[1],now); return true;
  }
  void connect(uint32_t now) { connected=true; lastPacket=now; haveSeq=false; haveCue=false; timedOut=false; haptic.stop(); }
  void disconnect() { connected=false; haptic.stop(); haveSeq=false; }
  void tick(uint32_t now) {
    if(!connected || !permitted) haptic.stop();
    if(connected && uint32_t(now-lastPacket)>7000) { haptic.stop(); timedOut=true; }
    haptic.tick(now);
  }
 private:
  bool haveSeq=false,haveCue=false; uint8_t lastSeq=0;
};
}
