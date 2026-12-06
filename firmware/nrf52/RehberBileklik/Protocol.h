#pragma once
#include <stdint.h>
#include <stddef.h>
namespace rehber {
constexpr uint8_t VERSION = 1;
enum Command : uint8_t {
  HEARTBEAT=0, LEFT=1, RIGHT=2, STRAIGHT=3, ARRIVED=4, STOP=5, FIND=6, STOP_ALL=7,
  WAIT_ACK=9, WAIT_TICK=10, ALERT_SMOKE=11, ALERT_SIREN=12, ALERT_HORN=13, ALERT_DOORBELL=14,
  HAPTIC_CLOCK=15, QUIET_ON=16, QUIET_OFF=17,
  PROFILE_CHILD=18, PROFILE_STANDARD=19, PROFILE_SENIOR=20, PROFILE_EXPERT=21,
  LIGHT_CHECK=22
};
constexpr uint8_t WAIT_FIX=8; // local-only, six short left pulses, never a direction cue
enum Event : uint8_t {
  STATUS=0, ACK=1, READ=2, REPEAT=3, STOPPED=4, LINK_LOST=5, LOW_BATTERY=6, CAMERA_RESULT=7,
  ASK_VOICE=8, FALL_SUSPECTED=9, FALL_CONFIRMED=10, FALL_CANCELLED=11,
  SOS_TRIGGERED=12, LIGHT_STATE=13, THERMAL_STATE=14, FIT_ADVICE=15
};
inline uint8_t checksum(const uint8_t* p, size_t n) {
  uint8_t c=0xA5; for(size_t i=0;i<n;i++) c^=p[i]; return c;
}
inline bool valid(const uint8_t* p,size_t n) {
  return n==4 && p[0]==VERSION && (p[1]<=STOP_ALL || (p[1]>=WAIT_ACK && p[1]<=LIGHT_CHECK)) && p[3]==checksum(p,3);
}
// Cooperative, bounded motor scheduler. All timing comparisons tolerate millis wrap.
class Haptics {
 public:
  uint8_t mask=0;
  bool isActive()const{return active;}
  uint8_t currentCommand()const{return command;}
  bool isUrgentActive()const{
    return active && (command==ALERT_SMOKE || command==ALERT_SIREN || command==ALERT_HORN);
  }
  void stop() { active=false; mask=0; }
  void start(uint8_t cmd,uint32_t now) {
    stop(); command=cmd; started=now;
    active=(cmd>=LEFT && cmd<=WAIT_FIX && cmd!=STOP && cmd!=STOP_ALL) ||
           (cmd>=WAIT_ACK && cmd<=ALERT_DOORBELL);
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
      case WAIT_ACK: mask=t<45?1:0; if(t>=45) stop(); break;
      case WAIT_TICK: mask=t<25?1:0; if(t>=25) stop(); break;
      case ALERT_SMOKE: {
        uint32_t slot=t%160;
        uint32_t idx=t/160;
        mask=slot<100?((idx&1)?2:1):0;
        if(t>=640) stop();
        break;
      }
      case ALERT_SIREN: {
        uint32_t cycle=t%340;
        mask=cycle<150?1:(cycle>=210&&cycle<280?2:0);
        if(t>=680) stop();
        break;
      }
      case ALERT_HORN:
        mask=(t<150)?1:((t>=230&&t<380)?2:0);
        if(t>=380) stop();
        break;
      case ALERT_DOORBELL:
        mask=(t<70)?1:((t>=180&&t<290)?2:0);
        if(t>=290) stop();
        break;
      default: stop();
    }
  }
 private:
  bool active=false; uint8_t command=STOP; uint32_t started=0;
};
class Controller {
 public:
  Haptics haptic;
  bool connected=false, permitted=true, timedOut=false, quietMode=false;
  uint8_t profileCode=1; // 0=Child, 1=Standard, 2=Senior, 3=Expert
  bool clockRequested=false, lightCheckRequested=false;
  uint32_t lastPacket=0, lastCue=0, lastWaitCue=0;
  bool accept(const uint8_t* p,size_t n,uint32_t now) {
    expireCooldowns(now);
    if(!connected || !valid(p,n)) return false;
    // Duplicate packets neither retrigger a cue nor extend the safety lease.
    if(haveSeq && p[2]==lastSeq) return false;
    lastSeq=p[2]; haveSeq=true; lastPacket=now; timedOut=false;
    const uint8_t op=p[1];
    if(op==STOP || op==STOP_ALL) { haptic.stop(); return true; }
    if(op==HEARTBEAT) return true;
    if(op==QUIET_ON) { quietMode=true; return true; }
    if(op==QUIET_OFF) { quietMode=false; return true; }
    if(op>=PROFILE_CHILD && op<=PROFILE_EXPERT) { profileCode=uint8_t(op-PROFILE_CHILD); return true; }
    if(op==HAPTIC_CLOCK) { clockRequested=true; return true; }
    if(op==LIGHT_CHECK) { lightCheckRequested=true; return true; }
    if(!permitted) return false;
    // Urgent environmental sound alerts bypass nav rate limit and quiet mode,
    // and may preempt non-urgent cues (smoke alarm preempts any lower alert too).
    if(op==ALERT_SMOKE || op==ALERT_SIREN || op==ALERT_HORN) {
      if(haptic.isUrgentActive() && haptic.currentCommand()==ALERT_SMOKE && op!=ALERT_SMOKE) return false;
      haptic.start(op,now); return true;
    }
    // Non-urgent cues must NEVER interrupt an active life-safety sound alarm.
    if(haptic.isUrgentActive()) return false;
    if(op==WAIT_ACK || op==WAIT_TICK) {
      if(quietMode && op==WAIT_TICK) return true;
      if(op==WAIT_TICK && haptic.isActive()) return false;
      if(op==WAIT_TICK && haveWaitCue && uint32_t(now-lastWaitCue)<800) return false;
      lastWaitCue=now; haveWaitCue=true; haptic.start(op,now); return true;
    }
    if(op==ALERT_DOORBELL && quietMode) return true;
    // Rate limit excessive navigation requests. Heartbeats remain independent.
    if(haveCue && uint32_t(now-lastCue)<2000) return false;
    lastCue=now; haveCue=true; haptic.start(op,now); return true;
  }
  void connect(uint32_t now) {
    connected=true; lastPacket=now; haveSeq=false; haveCue=false; haveWaitCue=false;
    timedOut=false; clockRequested=false; lightCheckRequested=false; haptic.stop();
  }
  void disconnect() { connected=false; haptic.stop(); haveSeq=false; haveCue=false; haveWaitCue=false; }
  void tick(uint32_t now) {
    expireCooldowns(now);
    if(!connected || !permitted) haptic.stop();
    if(connected && uint32_t(now-lastPacket)>7000) { haptic.stop(); timedOut=true; }
    haptic.tick(now);
  }
 private:
  void expireCooldowns(uint32_t now) {
    if(haveCue && uint32_t(now-lastCue)>=2000) haveCue=false;
    if(haveWaitCue && uint32_t(now-lastWaitCue)>=800) haveWaitCue=false;
  }
  bool haveSeq=false,haveCue=false,haveWaitCue=false; uint8_t lastSeq=0;
};
}
