#define REHBER_INPUT_PARK_TRANSPORT_FIXTURE_ONLY
#include "u575_input_park_transport_test.cpp"
#include "../../firmware/stm32u575/RehberU575InputPark/Stm32InputHallPark.h"
#include "../../firmware/stm32u575/RehberU575InputPark/LidSensorPark.h"
int main(){
 for(unsigned scene=0;scene<6;scene++){
  ++cases;inputReset();modelInputs=true;
  if(scene==1)missingFirst=true;
  if(scene==2)badFirst=true;
  if(scene==3)test_now=0xfffffff0U;
  if(scene==4)busState=0;
  if(scene==5)badOutput=true;
  rehber::lid::Stm32InputHallParkIo io;rehber::lid::InputHallPark input(io);
  LidSensorPark output;
  CHECK(output.begin());CHECK(input.begin());
  // Production ordering: input park waits for terminal old Hall boot parking.
  // Cover both successful old Hall sleep and failed old Hall identity; neither
  // may leave ownership active while the new sensors are accessed.
  for(unsigned i=0;i<650&&!input.done();i++){
   output.poll();
   if(output.ready()||output.state()==LidSensorPark::State::Failed)input.poll();
   else CHECK(inputReads==0&&inputWrites==0);
   if(scene==5&&i==15){busy=true;}
   if(scene==5&&i==35){busy=false;}
   test_now++;
  }
  CHECK(input.done());CHECK(scene<4?output.ready():output.state()==LidSensorPark::State::Failed);CHECK(!lidAuthorized&&!lidTransaction);
  if(scene==0||scene==3||scene==5){CHECK(input.allCommandsAcked());CHECK(inputSleeping[0]&&inputSleeping[1]);CHECK(inputRegs[0][12]==0x69&&inputRegs[1][12]==0x6f);}
  if(scene==1){CHECK(input.sleepCommandMask()==2&&input.error(0)==rehber::lid::InputHallPark::Error::Io);CHECK(inputSleeping[1]);}
  if(scene==2){CHECK(input.sleepCommandMask()==2&&input.error(0)==rehber::lid::InputHallPark::Error::Identity);CHECK(inputSleeping[1]);}
  if(scene==4){CHECK(input.sleepCommandMask()==0&&inputReads==0&&inputWrites==0);}
  auto oldReads=inputReads,oldWrites=inputWrites;for(unsigned j=0;j<50;j++){test_now++;output.poll();input.poll();}CHECK(inputReads==oldReads&&inputWrites==oldWrites);
 }
 std::printf("{\"scenarios\":%u,\"assertions\":%u,\"actual_boot_park_core_adapter_shared_transport_executed\":true,\"sensor_HAL_effects_mocked\":true}\n",cases,checks);
}
