#include "BoardPins.h"
#include "SerialCameraUart.h"
#include "Stm32BridgeGuard.h"
#include "Stm32CaptureHost.h"
#include "SerialCaptureApi.h"
#include "CaptureIdentityHardware.h"
#include <new>
#include "BoardStartup.h"
#include "CameraDmaHardware.h"
#include "NrfHostApplication.h"
#include "NavigationService.h"
#include "FlashHardware.h"
#include "UsbHardware.h"
#include "UsbRouteService.h"
#include "Stm32CameraPowerProbe.h"
#include "Stm32CameraConfigProbe.h"
#include "Stm32LidIo.h"
#include "LidSensorPark.h"
#include "Stm32InputHallPark.h"
#include "Stm32InputRaw.h"
#include "InputRawApi.h"
#include "Stm32LidCapture.h"
#include "LidCaptureApi.h"
#include "LidReadControl.h"
#include "LidReadApi.h"
#include "MotionApi.h"
#include "Stm32MotionSession.h"
#include "Stm32HealthRailIo.h"
#include "HealthRailApi.h"
#include "Stm32LogicPower.h"
#include "LogicPowerApi.h"
extern "C" bool Rehber_Clock160MHz(void);extern "C" bool Rehber_BoardStartupOff(void);
using namespace rehber_v11;
static CaptureIdentityFlash identityFlash;
static rehber::camera::CaptureIdentity<CaptureIdentityFlash> captureIdentity(identityFlash);
static bool identityAttempted=false,identityWriting=false;
static Stm32BridgeGuard bridgePower;
alignas(Stm32CaptureHost) static uint8_t serialCaptureStorage[sizeof(Stm32CaptureHost)];
static Stm32CaptureHost* serialCapture=nullptr;
static Stm32NrfBoard board;
static Stm32NavHaptic motor;
static Stm32RouteFlash flash;
static FlashRouteJournal journal(flash);
static rehber_v10::RouteStore store(journal);
static NrfHostApplication app(board,board,motor,&store);
static rehber::health::Stm32HealthRailIo healthRailIo;
static rehber::health::HealthRailMonitor healthRails(healthRailIo);
static rehber::health::Stm32LogicPower<NrfHostApplication> healthPower(app,healthRails);
static rehber::health::Stm32MotionSession<rehber::health::Stm32LogicPower<NrfHostApplication>> healthMotion(healthPower);
static Stm32CameraPowerProbe<NrfHostApplication> cameraPower(app);
static Stm32CameraConfigProbe<NrfHostApplication> cameraConfig(app);
static rehber::lid::Stm32LidIo<NrfHostApplication> lidIo(app);
static rehber::lid::LidMotion lid(lidIo);
static LidSensorPark lidPark;
static rehber::lid::Stm32InputHallParkIo inputParkIo;
static rehber::lid::InputHallPark inputPark(inputParkIo);
static rehber::sensor::Stm32InputRawSession inputRaw;
static Stm32LidCaptureIo<NrfHostApplication> captureIo(app);
static LidCaptureSession capture(captureIo);
class RouteUsbIo final:public UsbRouteIo {
 public:
 bool ready()const override{return Rehber_USBReady();}
 uint32_t epoch()const override{return Rehber_USBEpoch();}
 bool overflow()const override{return Rehber_USBOverflow();}
 int read(uint8_t* p,size_t n)override{return Rehber_USBRead(p,n);}
 int write(const uint8_t* p,size_t n)override{return Rehber_USBWrite(p,n);}
 bool serviceReady()const override{return !bridgePower.powered()&&!Rehber_ReadBusy()&&!inputRaw.busy()&&!capture.busy()&&lid.phase()==rehber::lid::MotionPhase::Disabled&&!cameraPower.busy()&&!cameraConfig.busy()&&app.serviceReady();}
 bool save(const uint8_t* p,size_t n)override{return app.saveRoute(p,n);}
};
static RouteUsbIo usbIo;
static UsbRouteService usbRoute(usbIo);
extern "C" bool Rehber_LoadRouteRam(const uint8_t* bytes,size_t size){return __get_IPSR()==0&&!bridgePower.powered()&&!Rehber_ReadBusy()&&!inputRaw.busy()&&!capture.busy()&&lid.phase()==rehber::lid::MotionPhase::Disabled&&app.loadRoute(bytes,size);}
volatile struct {uint32_t signature,phase,error,clock_hz,ticks,power,power_fault,identity,gnss,fix,utc_qualified;int32_t lat_e7,lon_e7;uint32_t accuracy_mm,route,haptic,waypoint,route_count,motor_healthy,navigation_fault,route_completed,stored_route,restore_attempted,camera_power,camera_fault,camera_probe,camera_id,camera_config,camera_config_state,camera_config_fault;} rehber_nrf_host_status;
extern "C" void SysTick_Handler(void){HAL_IncTick();++rehber_nrf_host_status.ticks;}
static void latched_fault(uint32_t code){rehber_nrf_host_status.error=code;rehber_nrf_host_status.phase=0xFFFFFFFFU;__disable_irq();for(;;)__WFI();}
static bool pressed(RehberPin pin){return HAL_GPIO_ReadPin(pin.port,pin.mask)==GPIO_PIN_RESET;}
class ReadIo final:public LidReadIo {
 bool clearInputs()const{return __get_IPSR()==0&&!pressed(REHBER_BUTTON_READ)&&!pressed(REHBER_BUTTON_STOP)&&!pressed(REHBER_USB_VBUS_N);}
 public:
 uint32_t now()const override{return HAL_GetTick();}
 bool externalBusy()const override{return inputRaw.busy()||cameraPower.busy()||cameraConfig.busy()||!motor.healthy()||app.status().haptic==rehber_v10::HapticState::Fault||app.status().power!=NrfBoardState::Off||(!Rehber_ReadBusy()&&!inputRaw.busy()&&(lid.busy()||capture.busy()));}
 bool feedbackBusy()const override{return app.feedbackBusy();}
 bool move(float target)override{
  return clearInputs()&&lidPark.ready()&&inputPark.allCommandsAcked()&&lid.configured()&&capture.configured()&&!capture.busy()&&!lid.busy()&&!externalBusy()&&app.serviceReady()&&Rehber_CameraQuiescent()&&lid.begin(target);
 }
 bool motionReady()const override{return Rehber_LidCapturePoseCheck();}
 bool motionFault()const override{return lid.phase()==rehber::lid::MotionPhase::Held||lid.phase()==rehber::lid::MotionPhase::Disabled;}
 bool captureBegin()override{return clearInputs()&&!externalBusy()&&!capture.busy()&&!lid.busy()&&app.serviceReady()&&Rehber_LidCapturePoseCheck()&&capture.begin();}
 bool captureFault()const override{return capture.phase()==LidCapturePhase::Held||(capture.phase()==LidCapturePhase::Idle&&capture.fault()!=LidCaptureFault::None);}
 bool image(LidImageView& view)const override{return capture.image(view);}
 bool releaseImage(uint32_t ticket)override{return capture.releaseImage(ticket);}
 void stopMotion()override{lid.stop();}
 void cancelCapture()override{capture.cancel();}
 bool clean()const override{return lid.phase()==rehber::lid::MotionPhase::Disabled&&capture.phase()==LidCapturePhase::Idle&&Rehber_CameraQuiescent();}
 bool held()const override{return lid.phase()==rehber::lid::MotionPhase::Held||capture.phase()==LidCapturePhase::Held;}
 bool cue(LidReadCue cue)override{return app.readFeedback(cue==LidReadCue::Ready?rehber_v10::HapticCue::ReadAccepted:cue==LidReadCue::Image?rehber_v10::HapticCue::Arrived:cue==LidReadCue::Stopped?rehber_v10::HapticCue::Stopped:rehber_v10::HapticCue::ReadFailed);}
 void quietCue()override{app.stopFeedback();}
 bool navigation()override{return __get_IPSR()==0&&!Rehber_SerialUartActive()&&!bridgePower.powered()&&!pressed(REHBER_BUTTON_STOP)&&!pressed(REHBER_USB_VBUS_N)&&!capture.busy()&&!lid.busy()&&lid.phase()==rehber::lid::MotionPhase::Disabled&&!externalBusy()&&app.requestNavigation();}
};
static ReadIo readIo;
static LidReadControl readControl(readIo);
extern "C" bool Rehber_ReadBusy(void){return __get_IPSR()!=0||readControl.busy();}
extern "C" bool Rehber_ReadBorrowImage(LidImageView* out){return __get_IPSR()==0&&out&&!pressed(REHBER_BUTTON_STOP)&&!pressed(REHBER_USB_VBUS_N)&&readControl.borrowImage(*out);}
extern "C" bool Rehber_ReadImageCancelled(uint32_t ticket){return __get_IPSR()!=0||pressed(REHBER_BUTTON_STOP)||pressed(REHBER_USB_VBUS_N)||readControl.frameCancelled(ticket);}
extern "C" bool Rehber_ReadFinishImage(uint32_t ticket){return __get_IPSR()==0&&readControl.finishImage(ticket);}
// Single foreground owner only. Caller keeps source buffer stable until return.
// Debug service keeps its released-button contract; USB uses its held-READ guard.
extern "C" bool Rehber_SaveRoute(const uint8_t* bytes,size_t size){
 if(__get_IPSR()!=0||bridgePower.powered()||(Rehber_ReadBusy()||inputRaw.busy())||capture.busy()||lid.phase()!=rehber::lid::MotionPhase::Disabled||pressed(REHBER_BUTTON_READ)||pressed(REHBER_BUTTON_STOP))return false;
 return app.saveRoute(bytes,size);
}
// Serialized foreground prototype API; not bound to READ/OCR or enabled at boot.
extern "C" bool Rehber_CameraPowerProbeBegin(void){
 if(__get_IPSR()!=0||bridgePower.powered()||(Rehber_ReadBusy()||inputRaw.busy())||capture.busy()||lid.busy()||pressed(REHBER_USB_VBUS_N)||pressed(REHBER_BUTTON_READ)||pressed(REHBER_BUTTON_STOP)||!app.serviceReady())return false;
 return cameraPower.begin();
}
extern "C" void Rehber_CameraPowerProbeStop(void){if(__get_IPSR()==0)cameraPower.stop();}
extern "C" bool Rehber_CameraConfigProbeBegin(void){
 if(__get_IPSR()!=0||bridgePower.powered()||(Rehber_ReadBusy()||inputRaw.busy())||capture.busy()||lid.busy()||pressed(REHBER_USB_VBUS_N)||pressed(REHBER_BUTTON_READ)||pressed(REHBER_BUTTON_STOP)||!app.serviceReady())return false;
 return cameraConfig.begin();
}
extern "C" void Rehber_CameraConfigProbeStop(void){if(__get_IPSR()==0)cameraConfig.stop();}
// Explicit foreground prototype services. No builtin pulse/angle/force calibration.
extern "C" bool Rehber_LidConfigure(const rehber::lid::MotionProfile* profile){
 if(__get_IPSR()!=0||bridgePower.powered()||(Rehber_ReadBusy()||inputRaw.busy())||!profile||capture.busy()||!lidPark.ready()||!inputPark.allCommandsAcked()||lid.busy()||cameraPower.busy()||cameraConfig.busy()||pressed(REHBER_USB_VBUS_N)||pressed(REHBER_BUTTON_READ)||pressed(REHBER_BUTTON_STOP)||!app.serviceReady()||!Rehber_CameraQuiescent())return false;
 return lid.configure(*profile);
}
extern "C" bool Rehber_LidMove(float degrees){
 if(__get_IPSR()!=0||bridgePower.powered()||(Rehber_ReadBusy()||inputRaw.busy())||capture.busy()||!lidPark.ready()||!inputPark.allCommandsAcked()||lid.busy()||cameraPower.busy()||cameraConfig.busy()||pressed(REHBER_USB_VBUS_N)||pressed(REHBER_BUTTON_READ)||pressed(REHBER_BUTTON_STOP)||!app.serviceReady()||!Rehber_CameraQuiescent())return false;
 return lid.begin(degrees);
}
extern "C" void Rehber_LidStop(void){if(__get_IPSR()==0){readControl.cancel();if(!readControl.borrowed())capture.cancel();lid.stop();}}
extern "C" bool Rehber_LidImageAllowed(void){
 bool edge=false,stop=false;
 return __get_IPSR()==0&&lid.imageAllowed(HAL_GetTick())&&Rehber_LidHardwareQuiet()&&Rehber_LidHardwareInput(LID_EDGE,&edge)&&edge&&Rehber_LidHardwareInput(LID_STOP_RELEASED,&stop)&&stop;
}
volatile struct {uint32_t phase,fault,configured,image_allowed,park;} rehber_lid_status;
// Renew an aged passive sample through the SAME Hall/ADC owner. A real missed
// >50ms lid service gap, contact, drift or invalid voltage remains a fault.
extern "C" bool Rehber_LidCapturePoseCheck(void){
 if(__get_IPSR()!=0)return false;
 if(!Rehber_LidImageAllowed()&&lid.phase()==rehber::lid::MotionPhase::Ready)
  lid.poll(pressed(REHBER_BUTTON_STOP)||pressed(REHBER_USB_VBUS_N));
 return Rehber_LidImageAllowed();
}
// Manual foreground capture services; unqualified/default capture stays off.
// Profile values require actual sensor/mount/warmup validation, not a preset.
extern "C" bool Rehber_LidCaptureConfigure(const LidCaptureProfile* profile){
 return __get_IPSR()==0&&!Rehber_ReadBusy()&&!inputRaw.busy()&&profile&&!capture.busy()&&!lid.busy()&&!cameraPower.busy()&&!cameraConfig.busy()&&app.serviceReady()&&capture.configure(*profile);
}
extern "C" bool Rehber_LidCaptureBegin(void){
 return __get_IPSR()==0&&!Rehber_ReadBusy()&&!inputRaw.busy()&&!capture.busy()&&!lid.busy()&&!cameraPower.busy()&&!cameraConfig.busy()&&!pressed(REHBER_USB_VBUS_N)&&!pressed(REHBER_BUTTON_READ)&&!pressed(REHBER_BUTTON_STOP)&&app.serviceReady()&&Rehber_LidImageAllowed()&&capture.begin();
}
extern "C" void Rehber_LidCaptureCancel(void){if(__get_IPSR()==0){if(readControl.busy())readControl.cancel();else capture.cancel();}}
extern "C" bool Rehber_LidCaptureImage(LidImageView* view){return __get_IPSR()==0&&!Rehber_ReadBusy()&&!inputRaw.busy()&&view&&capture.image(*view);}
extern "C" bool Rehber_LidCaptureRelease(uint32_t ticket){return __get_IPSR()==0&&!Rehber_ReadBusy()&&!inputRaw.busy()&&capture.releaseImage(ticket);}
volatile struct {uint32_t phase,fault,configured,image_bytes,image_ticket;} rehber_lid_capture_status;
volatile struct {uint32_t phase,fault,borrowed,cancelled,target_millidegrees;} rehber_lid_read_status;
// No automatic start and no rail-enable operation. These diagnostic APIs can
// run only after a future qualified health power owner supplies a live grant.
extern "C" bool Rehber_MotionBegin(void){return __get_IPSR()==0&&!Rehber_SerialUartActive()&&!bridgePower.powered()&&!pressed(REHBER_BUTTON_STOP)&&!pressed(REHBER_USB_VBUS_N)&&!Rehber_ReadBusy()&&!inputRaw.busy()&&!lid.busy()&&!capture.busy()&&!cameraPower.busy()&&!cameraConfig.busy()&&healthMotion.begin();}
extern "C" bool Rehber_MotionTake(rehber::health::MotionBatch* batch){
 if(!batch)return false;
 *batch={};return __get_IPSR()==0&&!Rehber_SerialUartActive()&&!bridgePower.powered()&&!pressed(REHBER_BUTTON_STOP)&&!pressed(REHBER_USB_VBUS_N)&&healthMotion.take(*batch);
}
extern "C" void Rehber_MotionStop(void){if(__get_IPSR()==0)healthMotion.stop();}
volatile struct {uint32_t fault,failed,stopped;} rehber_health_motion_status;
extern "C" bool Rehber_HealthRailsBegin(){return __get_IPSR()==0&&!Rehber_SerialUartActive()&&!bridgePower.powered()&&!pressed(REHBER_BUTTON_STOP)&&!pressed(REHBER_USB_VBUS_N)&&!lid.busy()&&!capture.busy()&&!healthPower.claimsAdc()&&!inputRaw.busy()&&healthRails.begin();}
extern "C" bool Rehber_HealthRailsTake(rehber::health::HealthRailSnapshot* out){
 if(!out)return false;
 *out={};return __get_IPSR()==0&&!Rehber_SerialUartActive()&&!bridgePower.powered()&&!pressed(REHBER_BUTTON_STOP)&&!pressed(REHBER_USB_VBUS_N)&&!healthPower.claimsAdc()&&healthRails.take(*out);
}
extern "C" void Rehber_HealthRailsCancel(){if(__get_IPSR()==0&&!healthPower.claimsAdc())healthRails.cancel();}
volatile struct {uint32_t busy,pending,fault;} rehber_health_adc_status;
extern "C" bool Rehber_LogicPowerConfigure(const rehber::health::LogicPowerProfile* profile){return __get_IPSR()==0&&profile&&healthPower.configure(*profile);}
extern "C" bool Rehber_LogicPowerBegin(){return __get_IPSR()==0&&!Rehber_SerialUartActive()&&!bridgePower.powered()&&!pressed(REHBER_BUTTON_STOP)&&!pressed(REHBER_USB_VBUS_N)&&!Rehber_ReadBusy()&&!inputRaw.busy()&&!lid.busy()&&!capture.busy()&&!cameraPower.busy()&&!cameraConfig.busy()&&healthPower.begin();}
extern "C" void Rehber_LogicPowerStop(){if(__get_IPSR()==0)healthPower.stop();}
extern "C" bool Rehber_LogicPowerReady(){return __get_IPSR()==0&&!Rehber_SerialUartActive()&&!bridgePower.powered()&&!pressed(REHBER_BUTTON_STOP)&&!pressed(REHBER_USB_VBUS_N)&&healthPower.ready();}
volatile struct {uint32_t state,fault,ready,lease,stopped;} rehber_logic_power_status;
volatile struct {uint32_t state,attempted,sleep_commands,error0,error1,sleep_at0,sleep_at1;} rehber_input_park_status;
// Explicit bench diagnostic. Raw fields never feed the motion position API.
extern "C" bool Rehber_InputRawRequest(){
 bool allowed=__get_IPSR()==0&&!bridgePower.powered()&&!pressed(REHBER_BUTTON_READ)&&!pressed(REHBER_BUTTON_STOP)&&!pressed(REHBER_USB_VBUS_N)&&lidPark.ready()&&inputPark.allCommandsAcked()&&
  !Rehber_ReadBusy()&&!capture.busy()&&lid.phase()==rehber::lid::MotionPhase::Disabled&&!cameraPower.busy()&&!cameraConfig.busy()&&!healthPower.ownsLease()&&!healthPower.claimsAdc()&&!healthRails.busy()&&app.serviceReady()&&motor.healthy()&&Rehber_CameraQuiescent();
 return inputRaw.begin(allowed);
}
extern "C" void Rehber_InputRawCancel(){if(__get_IPSR()==0)inputRaw.cancel();}
extern "C" bool Rehber_InputRawTake(rehber::sensor::TmagRawPair* out){
 if(!out)return false;
 *out={};return __get_IPSR()==0&&!Rehber_SerialUartActive()&&!bridgePower.powered()&&!pressed(REHBER_BUTTON_STOP)&&!pressed(REHBER_USB_VBUS_N)&&inputRaw.take(*out);
}
volatile struct {uint32_t state,error,busy,sleep_attempted,sleep_acked,repair_attempted,repair_acked;} rehber_input_raw_status;
static bool bridgeApplicationIdle(){
 return __get_IPSR()==0&&!pressed(REHBER_BUTTON_READ)&&!pressed(REHBER_BUTTON_STOP)&&!pressed(REHBER_USB_VBUS_N)&&
  !Rehber_ReadBusy()&&!inputRaw.busy()&&!capture.busy()&&!lid.busy()&&!cameraPower.busy()&&!cameraConfig.busy()&&
  !healthPower.ownsLease()&&!healthPower.claimsAdc()&&!healthRails.busy()&&lidPark.ready()&&inputPark.allCommandsAcked()&&app.serviceReady()&&motor.healthy();
}
extern "C" bool Rehber_SerialCameraAllow(){return bridgeApplicationIdle()&&bridgePower.uartReady();}
extern "C" bool Rehber_BridgeMonitorAllow(){return bridgeApplicationIdle();}
extern "C" bool Rehber_BridgeCommandAuthorized(){return __get_IPSR()==0&&bridgePower.commandAuthorized();}
extern "C" bool Rehber_BridgeConfigure(const BridgeCalibration* c,const rehber::camera::PowerQualification* q){return __get_IPSR()==0&&c&&q&&bridgePower.configure(*c,*q);}
extern "C" bool Rehber_BridgeClearFault(){return __get_IPSR()==0&&bridgePower.clear();}
extern "C" bool Rehber_BridgeRequestOn(){return __get_IPSR()==0&&captureIdentity.ready()&&bridgePower.on();}
extern "C" void Rehber_BridgeCancel(){if(__get_IPSR()==0)bridgePower.cancel();}
extern "C" void Rehber_BridgeRetryShutdown(){if(__get_IPSR()==0)bridgePower.retryShutdown();}
volatile struct {uint32_t state,fault;bool shutdown_acknowledged;} rehber_bridge_status;
extern "C" bool Rehber_SerialCaptureConfigure(const SerialUartQualification* q){return __get_IPSR()==0&&serialCapture&&q&&serialCapture->configure(*q);}
extern "C" bool Rehber_SerialCaptureRequest(){uint64_t e=0;uint32_t t=0;return __get_IPSR()==0&&serialCapture&&captureIdentity.next(e,t)&&serialCapture->request(e,t);}
extern "C" void Rehber_SerialCaptureStop(){if(__get_IPSR()==0&&serialCapture)serialCapture->stop();}
extern "C" bool Rehber_SerialCaptureJob(rehber::camera::OcrJobInfo* out){if(!out)return false;*out={};return __get_IPSR()==0&&serialCapture&&serialCapture->job(*out);}
extern "C" rehber::camera::FrameRead Rehber_SerialCaptureRead(const rehber::camera::OcrToken* t,uint32_t at,uint8_t* out,size_t capacity,size_t* n){if(!n)return rehber::camera::FrameRead::Invalid;*n=0;return __get_IPSR()==0&&serialCapture&&t?serialCapture->read(*t,at,out,capacity,*n):rehber::camera::FrameRead::Invalid;}
extern "C" bool Rehber_SerialCaptureMatches(const rehber::camera::OcrToken* t){return __get_IPSR()==0&&serialCapture&&t&&serialCapture->matches(*t);}
extern "C" bool Rehber_SerialCaptureRelease(const rehber::camera::OcrToken* t){return __get_IPSR()==0&&serialCapture&&t&&serialCapture->release(*t);}
volatile struct {uint32_t state;bool busy;} rehber_serial_capture_status;
extern "C" bool Rehber_CaptureIdentityWriteAllowed(){return __get_IPSR()==0&&identityWriting&&!bridgePower.powered()&&!Rehber_SerialUartActive()&&Rehber_SerialUartQuiet()&&bridgeApplicationIdle();}
volatile struct {uint32_t fault;uint64_t epoch;bool ready;} rehber_capture_identity_status;
extern "C" int main(void){
 rehber_nrf_host_status.signature=0x52554E48U;rehber_nrf_host_status.phase=1;
 if(HAL_Init()!=HAL_OK)latched_fault(1);
 if(!Rehber_BoardStartupOff())latched_fault(2);
 if(!Rehber_Clock160MHz())latched_fault(3);
 rehber_nrf_host_status.clock_hz=SystemCoreClock;
 if(!board.begin())latched_fault(4);
 if(!Rehber_LidHardwareBegin())latched_fault(10);
 if(!motor.begin())latched_fault(6);
 if(!app.begin(pressed(REHBER_BUTTON_READ),pressed(REHBER_BUTTON_STOP)))latched_fault(5);
 if(!Rehber_USBBegin())latched_fault(7);
 if(!Rehber_CameraBegin())latched_fault(8);
 bridgePower.begin();
 serialCapture=new(serialCaptureStorage)Stm32CaptureHost(bridgePower,Rehber_SerialImageStore(),Rehber_SerialImageReceiver());
 if(!serialCapture->begin())latched_fault(12);
 lidPark.begin();
 inputPark.begin();
 bool cableWasPresent=false;
 rehber_nrf_host_status.phase=2;
 for(;;){
  const bool cable=pressed(REHBER_USB_VBUS_N);
  if(cable&&!cableWasPresent)app.cancel();
  cableWasPresent=cable;
  const bool read=pressed(REHBER_BUTTON_READ),stop=pressed(REHBER_BUTTON_STOP);
  if(!identityAttempted&&bridgeApplicationIdle()&&!bridgePower.powered()&&Rehber_SerialUartQuiet()){identityAttempted=true;identityWriting=true;captureIdentity.reserve();identityWriting=false;}
  rehber_capture_identity_status.ready=captureIdentity.ready();rehber_capture_identity_status.epoch=captureIdentity.epoch();rehber_capture_identity_status.fault=uint32_t(captureIdentity.fault());
  bridgePower.poll(stop||cable||read);
  rehber_bridge_status.state=bridgePower.state();rehber_bridge_status.fault=bridgePower.fault();rehber_bridge_status.shutdown_acknowledged=bridgePower.shutdownAcknowledged();
  serialCapture->poll(stop||cable||read);
  Rehber_SerialUartPoll(HAL_GetTick(),stop||cable||read);
  rehber_serial_capture_status.state=serialCapture->state();rehber_serial_capture_status.busy=serialCapture->busy();
  Rehber_USBPoll(HAL_GetTick(),cable);
  lidPark.poll();
  if(lidPark.ready()||lidPark.state()==LidSensorPark::State::Failed)inputPark.poll();
  inputRaw.poll(stop||cable||read||!Rehber_CameraQuiescent()||!motor.healthy());
  rehber_input_raw_status.state=uint32_t(inputRaw.core().state());rehber_input_raw_status.error=uint32_t(inputRaw.core().error());rehber_input_raw_status.busy=inputRaw.busy();rehber_input_raw_status.sleep_attempted=inputRaw.core().sleepAttemptedMask();rehber_input_raw_status.sleep_acked=inputRaw.core().sleepAcknowledgedMask();rehber_input_raw_status.repair_attempted=inputRaw.repairAttemptedMask();rehber_input_raw_status.repair_acked=inputRaw.repairAcknowledgedMask();
  lid.poll(stop||cable);
  capture.poll((stop||cable)&&!readControl.borrowed());
  cameraPower.poll(stop||cable);
  cameraConfig.poll(stop||cable);
  app.poll(read,stop,cable||bridgePower.powered()||Rehber_SerialUartActive()||inputRaw.busy()||readControl.busy()||capture.busy()||lid.busy()||cameraPower.busy()||cameraConfig.busy(),true,healthPower.ownsLease());
  healthPower.poll(stop||cable||!motor.healthy());
  healthMotion.poll(stop||cable||!healthPower.ready());
  if(!healthPower.claimsAdc()){if(stop||cable)healthRails.cancel();else healthRails.poll();}
  rehber_logic_power_status.state=uint32_t(healthPower.state());rehber_logic_power_status.fault=uint32_t(healthPower.fault());rehber_logic_power_status.ready=healthPower.ready();rehber_logic_power_status.lease=healthPower.ownsLease();rehber_logic_power_status.stopped=healthPower.stoppedVerified();
  rehber_health_adc_status.busy=healthRails.busy();rehber_health_adc_status.pending=healthRails.pending();rehber_health_adc_status.fault=uint32_t(healthRails.fault());
  rehber_health_motion_status.fault=uint32_t(healthMotion.fault());rehber_health_motion_status.failed=healthMotion.failed();rehber_health_motion_status.stopped=healthMotion.stoppedVerified();
  readControl.poll(read,stop,cable);
  usbRoute.poll(HAL_GetTick(),read,stop);
  const auto&s=app.status();
  rehber_nrf_host_status.power=uint32_t(s.power);rehber_nrf_host_status.power_fault=uint32_t(s.powerFault);
  rehber_nrf_host_status.identity=uint32_t(s.identity);rehber_nrf_host_status.gnss=uint32_t(s.gnss);
  rehber_nrf_host_status.fix=s.fix;rehber_nrf_host_status.utc_qualified=s.utcQualified;rehber_nrf_host_status.lat_e7=s.lat_e7;rehber_nrf_host_status.lon_e7=s.lon_e7;rehber_nrf_host_status.accuracy_mm=s.accuracy_mm;
  rehber_nrf_host_status.route=uint32_t(s.route);rehber_nrf_host_status.haptic=uint32_t(s.haptic);rehber_nrf_host_status.waypoint=s.waypoint;rehber_nrf_host_status.route_count=s.routeCount;rehber_nrf_host_status.motor_healthy=s.motorHealthy;rehber_nrf_host_status.navigation_fault=s.navigationFault;rehber_nrf_host_status.route_completed=s.routeCompleted;rehber_nrf_host_status.stored_route=uint32_t(s.storedRoute);rehber_nrf_host_status.restore_attempted=s.restoreAttempted;
  rehber_nrf_host_status.camera_power=uint32_t(cameraPower.state());rehber_nrf_host_status.camera_fault=uint32_t(cameraPower.fault());rehber_nrf_host_status.camera_probe=uint32_t(cameraPower.result());rehber_nrf_host_status.camera_id=cameraPower.productId();
  rehber_nrf_host_status.camera_config=uint32_t(cameraConfig.result());rehber_nrf_host_status.camera_config_state=uint32_t(cameraConfig.configState());rehber_nrf_host_status.camera_config_fault=uint32_t(cameraConfig.configFault());
  rehber_input_park_status.state=uint32_t(inputPark.state());rehber_input_park_status.attempted=inputPark.attemptedMask();rehber_input_park_status.sleep_commands=inputPark.sleepCommandMask();rehber_input_park_status.error0=uint32_t(inputPark.error(0));rehber_input_park_status.error1=uint32_t(inputPark.error(1));rehber_input_park_status.sleep_at0=inputPark.sleepCommandAt(0);rehber_input_park_status.sleep_at1=inputPark.sleepCommandAt(1);
  rehber_lid_status.phase=uint32_t(lid.phase());rehber_lid_status.fault=uint32_t(lid.fault());rehber_lid_status.configured=lid.configured();rehber_lid_status.image_allowed=Rehber_LidImageAllowed();rehber_lid_status.park=uint32_t(lidPark.state());
  LidImageView view{};capture.image(view);
  rehber_lid_capture_status.phase=uint32_t(capture.phase());rehber_lid_capture_status.fault=uint32_t(capture.fault());rehber_lid_capture_status.configured=capture.configured();rehber_lid_capture_status.image_bytes=view.bytes;rehber_lid_capture_status.image_ticket=view.ticket;
  rehber_lid_read_status.phase=uint32_t(readControl.phase());rehber_lid_read_status.fault=uint32_t(readControl.fault());rehber_lid_read_status.borrowed=readControl.borrowed();rehber_lid_read_status.cancelled=readControl.cancelled();rehber_lid_read_status.target_millidegrees=uint32_t(readControl.targetAngle()*1000);
  __WFI();
 }
}
extern "C" void _init(void){}extern "C" void _fini(void){}
