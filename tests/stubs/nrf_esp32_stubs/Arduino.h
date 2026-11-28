#pragma once
#include <cstdint>
#include <cstddef>
#include <initializer_list>
#define CONFIG_IDF_TARGET_ESP32S3 1
using TaskHandle_t=void*;
inline TaskHandle_t task=reinterpret_cast<void*>(1);
inline TaskHandle_t xTaskGetCurrentTaskHandle(){return task;}
inline uint32_t ticks=0;
inline uint32_t millis(){return ticks;}
inline uint32_t delayedMicros=0;
inline void delayMicroseconds(uint32_t us){delayedMicros+=us;}
inline bool attached=false,detachOk=true,attachOk=true,dutyOk=true;
inline uint32_t frequency=20000000;
inline bool ledcAttachChannel(uint8_t p,uint32_t f,uint8_t resolution,uint8_t channel){attached=attachOk&&p==11&&resolution==1&&channel==0&&f==20000000;return attached;}
inline bool ledcDetach(uint8_t){attached=false;return detachOk;}
inline bool ledcWrite(uint8_t,uint32_t duty){return dutyOk&&duty==1;}
inline uint32_t ledcReadFreq(uint8_t){return frequency;}
inline void(*workerFunction)(void*)=nullptr;inline void *workerContext=nullptr;inline bool notification=false;
constexpr int pdPASS=1,pdTRUE=1,portMAX_DELAY=-1;
struct EndWorkerStep{};
inline int xTaskCreatePinnedToCore(void(*f)(void*),const char*,int,void *ctx,int,TaskHandle_t *handle,int){workerFunction=f;workerContext=ctx;*handle=reinterpret_cast<void*>(2);return pdPASS;}
inline void xTaskNotifyGive(TaskHandle_t){notification=true;}
inline int ulTaskNotifyTake(int,int){if(notification){notification=false;return 1;}throw EndWorkerStep{};}
inline void runWorkerStep(){try{workerFunction(workerContext);}catch(EndWorkerStep&) {}}

inline int pdMS_TO_TICKS(int ms){return ms;}
