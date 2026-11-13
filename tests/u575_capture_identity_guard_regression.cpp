#include "u575_capture_identity_fixture.h"
static Stm32BridgeGuard* runtime=nullptr;static bool ownerAllow=true,quietBroken=false,linkActive=false;static unsigned closes=0;
static uint8_t imageRam[1024];static rehber::camera::HostFrameStore imageStore(imageRam,sizeof(imageRam));static rehber::camera::Receiver<rehber::camera::HostFrameStore> imageRx(imageStore);
extern "C" bool Rehber_BoardStartupReady(){return startOK;}
bool Rehber_HealthAdcPinsReady(){return true;}
extern "C" bool Rehber_BridgeMonitorAllow(){return ownerAllow;}
extern "C" bool Rehber_BridgeCommandAuthorized(){return runtime&&runtime->commandAuthorized();}
extern "C" bool Rehber_SerialUartActive(){return linkActive;}
extern "C" void Rehber_SerialUartClose(){++closes;linkActive=false;imageRx.powerLost();}
extern "C" bool Rehber_SerialUartQuiet(){return !linkActive&&!quietBroken;}
rehber::camera::HostFrameStore& Rehber_SerialImageStore(){return imageStore;}
rehber::camera::Receiver<rehber::camera::HostFrameStore>& Rehber_SerialImageReceiver(){return imageRx;}
static void prepare(){inputReset();bridgePins=false;ownerAllow=true;quietBroken=linkActive=false;runtime=nullptr;adc.Instance=ADC1;adc.Instance->CR=0;adcState=adcConversions=adcStops=closes=advanceAt=extraDelay=0;nestedADC=toggleReady=false;imageStore.cancelAll();imageRx.cancel();GPIOC->IDR=GPIO_PIN_8;CHECK(Rehber_BridgePinsBegin());}
static BridgeCalibration calibration(){BridgeCalibration c;c.referenceAndEnvironmentVerified=true;c.host=c.bridge={2000000,0,10,true};return c;}
static rehber::camera::PowerQualification qualified(){return {true,true,true,true,true};}
static void polls(Stm32BridgeGuard& g,unsigned count){for(unsigned i=0;i<count;++i){++test_now;g.poll(false);}}
static void online(Stm32BridgeGuard& g){runtime=&g;g.begin();CHECK(g.configure(calibration(),qualified()));polls(g,21);CHECK(g.clear()&&g.on());CHECK(GPIOC->IDR&GPIO_PIN_6);polls(g,6);CHECK(GPIOC->IDR&GPIO_PIN_7);polls(g,6);GPIOC->IDR|=GPIO_PIN_9;polls(g,1);CHECK(g.state()==uint32_t(rehber::camera::PowerState::Online));}
int main(){
 {prepare();BridgeAdcRaw out;CHECK(Rehber_BridgeAdcSnapshot(&out));CHECK(out.factory14==8000&&out.referenceBefore==8000&&out.referenceAfter==8000&&out.bridge==0&&out.host==9000&&adcConversions==8&&adcStops==8&&!adcTransaction);++cases;}
 // Every actual HAL transfer failure, STOP cleanup, and shared poison latch.
 for(unsigned at=1;at<=28;++at){prepare();failAt=at;BridgeAdcRaw out{};out.host=22;CHECK(!Rehber_BridgeAdcSnapshot(&out)&&out.host==0&&!adcTransaction);bool stop=at%7==4||at%7==0;CHECK(adcPoisoned==stop);if(stop){unsigned before=calls;uint16_t value=99;CHECK(!Rehber_HealthAdcSample(rehber::health::RailInput::Reference,value)&&value==0);CHECK(!Rehber_BridgeAdcSnapshot(&out)&&calls==before);}++cases;}
 for(unsigned mode=0;mode<7;++mode){prepare();if(mode==0)adcTransaction=true;if(mode==1)adcPoisoned=true;if(mode==2)interruptMode=1;if(mode==3)ownerAllow=false;if(mode==4)adcState=HAL_ADC_STATE_REG_BUSY;if(mode==5)GPIOA->MODER=0;if(mode==6)startOK=false;BridgeAdcRaw out{};CHECK(!Rehber_BridgeAdcSnapshot(&out)&&adcConversions==0);interruptMode=0;++cases;}
 {prepare();nestedADC=true;BridgeAdcRaw out{};CHECK(Rehber_BridgeAdcSnapshot(&out)&&adcConversions==8&&!adcTransaction);++cases;}
 {prepare();slow=true;BridgeAdcRaw out{};CHECK(!Rehber_BridgeAdcSnapshot(&out)&&!adcTransaction&&adcStops==2&&!adcPoisoned);++cases;}
 for(uint32_t now:{100u,UINT32_MAX-1u}){prepare();test_now=now;BridgeAdcRaw out;CHECK(Rehber_BridgeAdcSnapshot(&out));uint16_t h=0,b=0;CHECK(bridgeConvert(out,calibration(),h,b)&&h==3296&&b==0);++cases;}
 for(unsigned mode=0;mode<12;++mode){prepare();BridgeAdcRaw out;CHECK(Rehber_BridgeAdcSnapshot(&out));BridgeCalibration c=calibration();switch(mode){case 0:c.host.physicalVerified=false;break;case 1:c.bridge.physicalVerified=false;break;case 2:c.referenceAndEnvironmentVerified=false;break;case 3:c.host.maximumTotalErrorMv=11;break;case 4:c.bridge.maximumTotalErrorMv=0;break;case 5:c.host.gainPpm=1899999;break;case 6:c.bridge.gainPpm=2100001;break;case 7:out.referenceAfter+=9;break;case 8:out.referenceBefore=0;break;case 9:out.publishedAt+=3;break;case 10:out.host=16383;break;case 11:out.factory14=0;break;}uint16_t h=55,b=55;CHECK(!bridgeConvert(out,c,h,b)&&h==0&&b==0);++cases;}
 {prepare();Stm32BridgeGuard g;runtime=&g;g.begin();polls(g,25);CHECK(!g.on()&&!g.clear()&&!(GPIOC->IDR&(GPIO_PIN_6|GPIO_PIN_7)));CHECK(!Rehber_BridgeOutput(0,true));CHECK(!g.configure({},qualified()));++cases;}
 {prepare();Stm32BridgeGuard g;online(g);g.cancel();CHECK(!(GPIOC->IDR&(GPIO_PIN_6|GPIO_PIN_7))&&!linkActive&&g.shutdownAcknowledged());++cases;}
 // Reconfiguration cannot use the prior profile's cached OFF stability.
 {prepare();Stm32BridgeGuard g;runtime=&g;g.begin();CHECK(g.configure(calibration(),qualified()));polls(g,21);CHECK(g.clear());CHECK(g.configure(calibration(),qualified()));CHECK(!g.clear()&&!g.on());polls(g,21);CHECK(g.clear()&&g.on());++cases;}
 for(unsigned mode=0;mode<7;++mode){prepare();Stm32BridgeGuard g;online(g);if(mode==0)GPIOC->IDR&=~GPIO_PIN_8;if(mode==1)GPIOC->IDR&=~GPIO_PIN_9;if(mode==2)ownerAllow=false;if(mode==3)adcPoisoned=true;if(mode==4)GPIOA->MODER=0;if(mode==5)stuck=true;if(mode==6)quietBroken=true;
  if(mode>=5)g.cancel();else polls(g,1);
  CHECK(g.state()==uint32_t(rehber::camera::PowerState::Latched));if(mode!=5)CHECK(!(GPIOC->IDR&(GPIO_PIN_6|GPIO_PIN_7)));if(mode>=5)CHECK(!g.shutdownAcknowledged());++cases;}
 // Changes during the bounded ADC/GPIO bracket are NOT published as samples;
 // repeated ambiguity expires the prior sample instead of extending freshness.
 {prepare();Stm32BridgeGuard g;online(g);toggleReady=true;polls(g,6);CHECK(g.state()==uint32_t(rehber::camera::PowerState::Latched)&&!(GPIOC->IDR&GPIO_PIN_6));++cases;}
 {prepare();Stm32BridgeGuard g;online(g);BridgePins p;CHECK(Rehber_BridgeReadPins(&p)&&p.powerHigh&&p.requestHigh&&p.ready&&p.faultN);interruptMode=1;CHECK(!Rehber_BridgeReadPins(&p)&&!Rehber_BridgeOutput(0,false));interruptMode=0;g.poll(true);CHECK(!(GPIOC->IDR&GPIO_PIN_6));++cases;}
 // Ordinary guard cancel preserves a sealed job; STOP revokes it too.
 {prepare();Stm32BridgeGuard g;runtime=&g;g.begin();const uint8_t b[]={255,216,255,217};CHECK(imageStore.reserve(77,1,test_now)&&imageStore.begin(4)&&imageStore.write(0,b,4)&&imageStore.commit(77,1,4,rehber::camera::crc32(b,4)));rehber::camera::OcrJobInfo j;CHECK(imageStore.seal(test_now,j));g.cancel();CHECK(imageStore.matches(j.token,test_now));g.poll(true);CHECK(!imageStore.matches(j.token,test_now));++cases;}
 for(uint32_t base:{100u,UINT32_MAX-1u})for(unsigned delay:{2u,3u}){prepare();test_now=base;advanceAt=8;extraDelay=delay;BridgeAdcRaw out;CHECK(Rehber_BridgeAdcSnapshot(&out)==(delay==2));CHECK(!adcTransaction&&!adcPoisoned);if(delay==2)CHECK(uint32_t(out.publishedAt-out.startedAt)==2);++cases;}
 {prepare();Stm32BridgeGuard g;online(g);CHECK(g.uartReady());test_now+=6;CHECK(!g.uartReady()&&!(GPIOC->IDR&GPIO_PIN_6));++cases;}
 {prepare();Stm32BridgeGuard g;online(g);CHECK(!g.configure(calibration(),qualified())&&!(GPIOC->IDR&GPIO_PIN_6));CHECK(!g.on());++cases;}
 {prepare();Stm32BridgeGuard g;online(g);CHECK(!Rehber_BridgeOutput(0,true)&&!Rehber_BridgeOutput(1,true));CHECK(Rehber_BridgeOutput(0,false));polls(g,1);CHECK(g.state()==uint32_t(rehber::camera::PowerState::Latched));++cases;}
 std::cout<<"{\"native_bridge_cases\":"<<cases<<",\"assertions\":"<<checks<<",\"actual_transport_GPIO_guard_adapter_executed\":true,\"main_cpp_executed\":false,\"physical_test\":false}\n";
}
