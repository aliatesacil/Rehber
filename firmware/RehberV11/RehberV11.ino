#include "Esp32NrfBoard.h"
using namespace rehber_v11;
Esp32NrfBoard board(Wire);
NrfBoardController controller(board);
NrfModelProbe probe(board);
bool initialized=false,probePending=false;
uint32_t readyAt=0;
char command[24]={};size_t commandLength=0;bool commandOverflow=false;
NrfBoardState lastState=NrfBoardState::Uninitialized;
NrfProbeState lastProbe=NrfProbeState::Idle;

// Protocol replies are queued whole and drained as the USB CDC buffer frees up so loop() never blocks.
static uint8_t serialOut[512];static size_t serialHead=0,serialLen=0;
void drainSerial(){
 if(!Serial){serialHead=serialLen=0;return;}
 while(serialLen){
  const int room=Serial.availableForWrite();if(room<=0)return;
  size_t n=serialLen;if(n>size_t(room))n=size_t(room);if(n>sizeof(serialOut)-serialHead)n=sizeof(serialOut)-serialHead;
  const size_t w=Serial.write(serialOut+serialHead,n);if(!w)return;
  serialHead=(serialHead+w)%sizeof(serialOut);serialLen-=w;
 }
}
void message(const char *s){
 drainSerial();
 const size_t n=strlen(s);
 if(!Serial||n>sizeof(serialOut)-serialLen)return;
 for(size_t i=0;i<n;++i)serialOut[(serialHead+serialLen+i)%sizeof(serialOut)]=uint8_t(s[i]);
 serialLen+=n;drainSerial();
}
void status() {
  char s[128];
  snprintf(s,sizeof(s),"NRF state=%u fault=%u probe=%u VDD_mV=%u; physical validation pending\n",
      unsigned(controller.state()),unsigned(controller.fault()),unsigned(probe.state()),controller.supply().main);
  message(s);
}
void handleCommand() {
  command[commandLength]=0;
  if ((!strcmp(command,"start")||!strcmp(command,"debug"))&&initialized) {
    bool stopHigh=false;
    if (!board.input(10,stopHigh)||!stopHigh) {message("Start refused: STOP is held\n");return;}
    const bool debug=!strcmp(command,"debug");
    probe.cancel();const bool accepted=controller.start(debug?NrfStartMode::Programming:NrfStartMode::Serial);
    probePending=accepted&&!debug;message(accepted?"Power start accepted\n":"Power start refused\n");
  } else if (!strcmp(command,"stop")) {
    probe.cancel();probePending=false;message(controller.stop()?"Sequenced shutdown requested\n":"Shutdown held; inspect state\n");
  } else if (!strcmp(command,"recover")&&initialized) {
    probe.cancel();probePending=false;message(controller.begin()?"Explicit recovery started\n":"Recovery refused\n");
  } else if (!strcmp(command,"status")) status();
  else message("Commands: start, debug, stop, recover, status\n");
}
void setup() {
  Serial.begin(115200); // USB CDC only. Nothing writes Serial0 / UART0.
  initialized=board.begin();
  if (initialized) initialized=controller.begin();
  message("REHBER v11 nRF9151 host bring-up; not the complete assistive application\n");
  message(initialized?"Initializing isolated board controls\n":"Initialization failed; main supply state unconfirmed\n");
}
void loop() {
  drainSerial();
  if (initialized) controller.poll();
  // Physical STOP is active-low; the request is idempotent during shutdown.
  bool stopHigh=true;
  if (initialized&&board.input(10,stopHigh)&&!stopHigh) {
    probe.cancel();probePending=false;controller.stop();
  }
  if (controller.state()!=lastState) {
    lastState=controller.state();
    if (controller.ready()) readyAt=millis();
    else if (controller.programming()) message("SWD programming power ready; UART isolated; probe fixture not qualified\n");
    else if (lastState==NrfBoardState::Fault||lastState==NrfBoardState::Held) {probe.cancel();probePending=false;}
    status();
  }
  if (probePending&&controller.ready()&&uint32_t(millis()-readyAt)>=500) {
    probePending=false;probe.begin();
  }
  if (controller.ready()) probe.poll();
  if (probe.state()!=lastProbe) {
    lastProbe=probe.state();status();
    if (lastProbe==NrfProbeState::Failed) controller.stop();
    if (lastProbe==NrfProbeState::Matched) message("nRF9151-LACA reply matched; network/GNSS/OCR not tested\n");
  }
  for (unsigned count=0;count<32&&Serial.available();++count) {
    const int c=Serial.read();
    if (c=='\r') continue;
    if (c=='\n') {
      if (!commandOverflow&&commandLength) handleCommand();
      commandLength=0;commandOverflow=false;
    } else if (c<32||c>126||commandLength==sizeof(command)-1) commandOverflow=true;
    else if (!commandOverflow) command[commandLength++]=char(c);
  }
  delay(1);
}
