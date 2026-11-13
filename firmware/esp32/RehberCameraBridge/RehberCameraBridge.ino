#include "EspCameraBackend.h"
using namespace rehber::bridge;
static EspCameraBackend backend;
static CameraSource<EspCameraBackend> source(backend);
static TaskHandle_t worker=nullptr,foreground=nullptr;
static bool caller(){return !xPortInIsrContext()&&foreground==xTaskGetCurrentTaskHandle();}
static void cameraWorker(void*){for(;;){ulTaskNotifyTake(pdTRUE,portMAX_DELAY);source.work();}}
// Foreground commissioning APIs only. No UART transport, power sequencing or
// production READ path is implied. All qualifications and pins start empty.
extern "C" bool Rehber_BridgeCameraConfigure(const CameraPins* p,const Qualification* q){return caller()&&worker&&p&&q&&source.configure(*p,*q);}
extern "C" bool Rehber_BridgeCameraRequest(uint64_t e,uint32_t t){return caller()&&worker&&source.begin(e,t,millis());}
extern "C" CaptureResult Rehber_BridgeCameraPoll(Control* c){return caller()&&c?source.poll(millis(),*c):CaptureResult::Failed;}
extern "C" void Rehber_BridgeCameraCancel(){if(caller())source.cancel();}
extern "C" bool Rehber_BridgeCameraAcquire(uint64_t e,uint32_t t,uint32_t* n,uint32_t* crc){return caller()&&n&&crc&&source.acquire(e,t,*n,*crc);}
extern "C" bool Rehber_BridgeCameraRead(uint32_t at,uint8_t* b,size_t n){return caller()&&source.read(at,b,n);}
extern "C" void Rehber_BridgeCameraRelease(){if(caller())source.release();}
volatile uint32_t rehber_bridge_camera_phase=0;
void setup(){foreground=xTaskGetCurrentTaskHandle();if(xTaskCreatePinnedToCore(cameraWorker,"camera-source",8192,nullptr,1,&worker,0)==pdPASS)backend.setWorker(worker);else worker=nullptr;}
void loop(){rehber_bridge_camera_phase=uint32_t(source.phase());delay(1);}
