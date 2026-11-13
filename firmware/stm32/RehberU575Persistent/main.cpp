#include "BoardPins.h"
#include "NrfHostApplication.h"
#include "NavigationService.h"
#include "FlashHardware.h"
extern "C" bool Rehber_Clock160MHz(void);extern "C" bool Rehber_BoardStartupOff(void);
using namespace rehber_v11;
static Stm32NrfBoard board;
static Stm32NavHaptic motor;
static Stm32RouteFlash flash;
static FlashRouteJournal journal(flash);
static rehber_v10::RouteStore store(journal);
static NrfHostApplication app(board,board,motor,&store);
extern "C" bool Rehber_LoadRouteRam(const uint8_t* bytes,size_t size){return __get_IPSR()==0&&app.loadRoute(bytes,size);}
volatile struct {uint32_t signature,phase,error,clock_hz,ticks,power,power_fault,identity,gnss,fix,utc_qualified;int32_t lat_e7,lon_e7;uint32_t accuracy_mm,route,haptic,waypoint,route_count,motor_healthy,navigation_fault,route_completed,stored_route,restore_attempted;} rehber_nrf_host_status;
extern "C" void SysTick_Handler(void){HAL_IncTick();++rehber_nrf_host_status.ticks;}
static void latched_fault(uint32_t code){rehber_nrf_host_status.error=code;rehber_nrf_host_status.phase=0xFFFFFFFFU;__disable_irq();for(;;)__WFI();}
static bool pressed(RehberPin pin){return HAL_GPIO_ReadPin(pin.port,pin.mask)==GPIO_PIN_RESET;}
// Single foreground owner only. Caller keeps source buffer stable until return.
// USB CDC is not yet connected; debugger/service integration can call this entry.
extern "C" bool Rehber_SaveRoute(const uint8_t* bytes,size_t size){
 if(__get_IPSR()!=0||pressed(REHBER_BUTTON_READ)||pressed(REHBER_BUTTON_STOP))return false;
 return app.saveRoute(bytes,size);
}
extern "C" int main(void){
 rehber_nrf_host_status.signature=0x52554E48U;rehber_nrf_host_status.phase=1;
 if(HAL_Init()!=HAL_OK)latched_fault(1);
 if(!Rehber_BoardStartupOff())latched_fault(2);
 if(!Rehber_Clock160MHz())latched_fault(3);
 rehber_nrf_host_status.clock_hz=SystemCoreClock;
 if(!board.begin())latched_fault(4);
 if(!motor.begin())latched_fault(6);
 if(!app.begin(pressed(REHBER_BUTTON_READ),pressed(REHBER_BUTTON_STOP)))latched_fault(5);
 rehber_nrf_host_status.phase=2;
 for(;;){
  app.poll(pressed(REHBER_BUTTON_READ),pressed(REHBER_BUTTON_STOP));const auto&s=app.status();
  rehber_nrf_host_status.power=uint32_t(s.power);rehber_nrf_host_status.power_fault=uint32_t(s.powerFault);
  rehber_nrf_host_status.identity=uint32_t(s.identity);rehber_nrf_host_status.gnss=uint32_t(s.gnss);
  rehber_nrf_host_status.fix=s.fix;rehber_nrf_host_status.utc_qualified=s.utcQualified;rehber_nrf_host_status.lat_e7=s.lat_e7;rehber_nrf_host_status.lon_e7=s.lon_e7;rehber_nrf_host_status.accuracy_mm=s.accuracy_mm;
  rehber_nrf_host_status.route=uint32_t(s.route);rehber_nrf_host_status.haptic=uint32_t(s.haptic);rehber_nrf_host_status.waypoint=s.waypoint;rehber_nrf_host_status.route_count=s.routeCount;rehber_nrf_host_status.motor_healthy=s.motorHealthy;rehber_nrf_host_status.navigation_fault=s.navigationFault;rehber_nrf_host_status.route_completed=s.routeCompleted;rehber_nrf_host_status.stored_route=uint32_t(s.storedRoute);rehber_nrf_host_status.restore_attempted=s.restoreAttempted;
  __WFI();
 }
}
extern "C" void _init(void){}extern "C" void _fini(void){}
