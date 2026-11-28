#pragma once
unsigned idleHookCalls=0;
int agileFaultRegister=0x4f;
std::string idleEvent;
void idleEventHook(unsigned ms){
 if(cpuMockMHz!=80)return;
 CHECK(ms==10&&power.state()==NrfBoardState::Off&&peripheralsIdle()&&!readSession.active());
 CHECK(!board.uart&&!levels[7]&&!levels[8]&&!capture.busy()&&!i2s_mock::handle.running);
 if(++idleHookCalls!=3)return;
 if(idleEvent=="read")board.readHigh=false;
 if(idleEvent=="stop")board.stopHigh=false;
 if(idleEvent=="usb"){Serial.plugged=true;Serial.connected=true;Serial.input="K";}
 if(idleEvent=="input")board.inputOk=false;
 if(idleEvent=="iox")board.reg[0][2]^=1;
 if(idleEvent=="agile")board.reg[0][agileFaultRegister]^=1;
 if(idleEvent=="restore")failRestore=true;
}
void idleScenario(const std::string& mode){
 CHECK(idlePower.healthy()&&idlePower.entries()==0);Serial.connected=false;
 if(mode=="idle_nav"){
  Serial.connected=true;usb('F',routeRecord());Serial.connected=false;
  run(1500);const auto n=idlePower.entries();CHECK(n>0);
  board.readHigh=false;run(3100);board.readHigh=true;run(6500);
  CHECK(gps.active()&&route.waypoint()==1&&idlePower.entries()==n);
  board.latitude=410003000;run(5000);
  CHECK(!route.active()&&!gps.active()&&power.state()==NrfBoardState::Off);
  run(1500);CHECK(idlePower.entries()>n);return;
 }
 idleEvent=mode.substr(5);idleDelayHook=idleEventHook;
 if(mode=="idle_usb_guard"){
  Serial.plugged=true;run(2500);CHECK(idlePower.entries()==0);Serial.plugged=false;
  run(1100);CHECK(idlePower.entries()>0);return;
 }
 if(mode=="idle_slow_fail"||mode=="idle_readback_fail"){
  failSlow=mode=="idle_slow_fail";badSlowReadback=mode=="idle_readback_fail";
  run(1200);CHECK(idlePower.entries()==0&&!idlePower.enabled()&&idlePower.healthy()&&cpuMockMHz==240);
  aim();press();until([]{return readSession.state()==ReadState::Done;});CHECK(workerRuns==1);return;
 }
 until([]{return idlePower.entries()>0;},2500);
 if(mode=="idle_read"){
  CHECK(idleHookCalls==3&&!board.readHigh&&cpuMockMHz==240);
  run(80);board.readHigh=true;until([]{return readSession.state()==ReadState::Aim;});
  const auto n=idlePower.entries();run(1500);CHECK(idlePower.entries()==n); // Aim must keep polling.
  press();until([]{return readSession.state()==ReadState::Done;});CHECK(workerRuns==1&&board.opens==1);
  run(1500);CHECK(idlePower.entries()>n&&power.state()==NrfBoardState::Off);
 }else if(mode=="idle_stop"){
  CHECK(idleHookCalls==3&&!board.stopHigh);const auto n=idlePower.entries();run(1200);
  CHECK(idlePower.entries()==n&&!workerRuns&&!board.opens);board.stopHigh=true;run(1200);CHECK(idlePower.entries()>n);
 }else if(mode=="idle_usb"){
  CHECK(idleHookCalls==3);run(50);CHECK(Serial.output.find("REHBER-V10-CONFIG/1")!=std::string::npos);
  const auto n=idlePower.entries();usb('P',configRecord());usb('F',routeRecord());run(1200);
  CHECK(commits==3&&route.count()==2&&idlePower.entries()==n);
 }else if(mode=="idle_input"){
  CHECK(idleHookCalls==3);const auto n=idlePower.entries();run(1200);CHECK(idlePower.entries()==n&&!workerRuns&&!board.opens);
 }else if((mode=="idle_iox"||mode=="idle_agile")){
  CHECK(idleHookCalls==100&&power.state()==NrfBoardState::Held);const auto n=idlePower.entries();run(1200);
  CHECK(idlePower.entries()==n&&!board.levels[48]&&!workerRuns&&!board.opens);
 }else if(mode=="idle_restore"){
  CHECK(idleHookCalls==100&&!idlePower.healthy()&&!idlePower.enabled()&&cpuMockMHz==80);
  Serial.connected=true;Serial.input="gcav";board.readHigh=false;run(3200);board.readHigh=true;run(50);
  CHECK(!board.opens&&!board.uart&&!capture.busy()&&!mp3.active()&&Serial.input=="gcav");
 }else if(mode=="idle_flow"){
  CHECK(idleHookCalls==100&&idlePower.reducedMs()==1000);idleDelayHook=nullptr;
  const auto n=idlePower.entries();aim();press();until([]{return readSession.state()==ReadState::Done;});
  CHECK(idlePower.entries()==n&&workerRuns==1&&board.opens==1);run(1200);CHECK(idlePower.entries()>n);
 }else assert(false);
}
