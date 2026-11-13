#include "EspCameraBackend.h"
#include "EspUart.h"
using namespace rehber::bridge;
static_assert(CONFIG_ARDUINO_RUNNING_CORE==1&&CONFIG_FREERTOS_HZ==1000,"Qualified scheduling candidate requires pinned core1 and1kHz tick");
static EspCameraBackend backend;static EspUart uart;
static BridgeRuntime<EspCameraBackend,EspUart> bridge(backend,uart);
static TaskHandle_t worker=nullptr,foreground=nullptr;
static bool caller(){return !xPortInIsrContext()&&xPortGetCoreID()==1&&foreground==xTaskGetCurrentTaskHandle();}
static void cameraWorker(void*){for(;;){ulTaskNotifyTake(pdTRUE,portMAX_DELAY);bridge.work();}}
extern "C" bool Rehber_BridgeSerialOpen(const CameraPins* p,const Qualification* cq,const SerialQualification* sq){return caller()&&worker&&p&&cq&&sq&&bridge.open(*p,*cq,*sq,millis());}
extern "C" void Rehber_BridgeSerialStop(){if(caller())bridge.stop();}
volatile struct {uint32_t online,fault,source,session;} rehber_serial_bridge_status;
void setup(){foreground=xTaskGetCurrentTaskHandle();if(xTaskCreatePinnedToCore(cameraWorker,"camera-source",8192,nullptr,1,&worker,0)==pdPASS)backend.setWorker(worker);else worker=nullptr;}
void loop(){bridge.poll(millis());rehber_serial_bridge_status.online=bridge.online();rehber_serial_bridge_status.fault=uint32_t(bridge.fault());rehber_serial_bridge_status.source=uint32_t(bridge.sourcePhase());rehber_serial_bridge_status.session=uint32_t(bridge.sessionState());delay(1);}
