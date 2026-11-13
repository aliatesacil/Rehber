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

void status() {
  Serial.printf("NRF state=%u fault=%u probe=%u VDD_mV=%u; physical validation pending\n",
      unsigned(controller.state()),unsigned(controller.fault()),unsigned(probe.state()),controller.supply().main);
}
void handleCommand() {
  command[commandLength]=0;
  if ((!strcmp(command,"start")||!strcmp(command,"debug"))&&initialized) {
    bool stopHigh=false;
    if (!board.input(10,stopHigh)||!stopHigh) {Serial.println("Start refused: STOP is held");return;}
    const bool debug=!strcmp(command,"debug");
    probe.cancel();const bool accepted=controller.start(debug?NrfStartMode::Programming:NrfStartMode::Serial);
    probePending=accepted&&!debug;Serial.println(accepted?"Power start accepted":"Power start refused");
  } else if (!strcmp(command,"stop")) {
    probe.cancel();probePending=false;Serial.println(controller.stop()?"Sequenced shutdown requested":"Shutdown held; inspect state");
  } else if (!strcmp(command,"recover")&&initialized) {
    probe.cancel();probePending=false;Serial.println(controller.begin()?"Explicit recovery started":"Recovery refused");
  } else if (!strcmp(command,"status")) status();
  else Serial.println("Commands: start, debug, stop, recover, status");
}
void setup() {
  Serial.begin(115200); // USB CDC only. Nothing writes Serial0 / UART0.
  initialized=board.begin();
  if (initialized) initialized=controller.begin();
  Serial.println("REHBER v11 nRF9151 host bring-up; not the complete assistive application");
  Serial.println(initialized?"Initializing isolated board controls":"Initialization failed; main supply state unconfirmed");
}
void loop() {
  if (initialized) controller.poll();
  // Physical STOP is active-low; the request is idempotent during shutdown.
  bool stopHigh=true;
  if (initialized&&board.input(10,stopHigh)&&!stopHigh) {
    probe.cancel();probePending=false;controller.stop();
  }
  if (controller.state()!=lastState) {
    lastState=controller.state();
    if (controller.ready()) readyAt=millis();
    else if (controller.programming()) Serial.println("SWD programming power ready; UART isolated; probe fixture not qualified");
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
    if (lastProbe==NrfProbeState::Matched) Serial.println("nRF9151-LACA reply matched; network/GNSS/OCR not tested");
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
