#include "SystemAudioI2s.h"
#include <iostream>
using namespace rehber_v10;
int main(){
 int cases=0;int16_t pcm[300]{};size_t accepted=99;
 auto reset=[](){i2s_mock::reset();gpio_mock::calls=0;gpio_mock::failAt=0;task=reinterpret_cast<void*>(1);};
 {reset();SystemAudioI2s io;assert(!io.write(pcm,1,accepted)&&accepted==0);++cases;}
 {reset();SystemAudioI2s io;assert(io.start16kStereo16());const auto &c=i2s_mock::config;const auto &s=i2s_mock::standard;
  assert(c.id==1&&c.role==I2S_ROLE_MASTER&&c.dma_desc_num==4&&c.dma_frame_num==128&&c.auto_clear_after_cb&&!c.auto_clear_before_cb);
  assert(s.clk_cfg.sample_rate_hz==16000&&s.slot_cfg.data_bit_width==16&&s.slot_cfg.slot_bit_width==16&&s.slot_cfg.slot_mode==2&&s.slot_cfg.bit_shift);
  assert(s.gpio_cfg.bclk==38&&s.gpio_cfg.ws==39&&s.gpio_cfg.dout==40&&s.gpio_cfg.mclk==-1&&s.gpio_cfg.din==-1);++cases;
  pcm[0]=100;pcm[1]=-100;assert(io.write(pcm,150,accepted)&&accepted==128&&i2s_mock::timeout==0);pcm[0]=0;
  assert(i2s_mock::copied.front()==100&&i2s_mock::copied[1]==-100);++cases;
  i2s_mock::capacity=28;i2s_mock::writeStatus=ESP_ERR_TIMEOUT;assert(io.write(pcm,128,accepted)&&accepted==7);++cases;
  i2s_mock::capacity=0;assert(io.write(pcm,128,accepted)&&accepted==0);++cases;
  assert(!io.write(nullptr,1,accepted)&&accepted==0);assert(io.write(nullptr,0,accepted)&&accepted==0);++cases;
  task=reinterpret_cast<void*>(2);auto calls=i2s_mock::trace.size();assert(!io.write(pcm,1,accepted));assert(!io.start16kStereo16());io.stopAndClear();assert(i2s_mock::trace.size()==calls);task=reinterpret_cast<void*>(1);++cases;
  io.stopAndClear();assert(!i2s_mock::handle.allocated);assert(i2s_mock::trace.back()=="delete");
  for(int pin:{38,39,40}){assert(levels[pin]==0&&directions[pin]==GPIO_MODE_OUTPUT);}++cases;
  auto news=i2s_mock::newCalls;io.stopAndClear();assert(io.start16kStereo16()&&i2s_mock::newCalls==news+1);io.stopAndClear();++cases;
 }
 for(const char *stage:{"new","init","enable"}){reset();SystemAudioI2s io;i2s_mock::fail=stage;
  assert(!io.start16kStereo16()&&!i2s_mock::handle.allocated);io.stopAndClear();++cases;}
 for(size_t invalid:{size_t(1),size_t(513)}){reset();SystemAudioI2s io;assert(io.start16kStereo16());i2s_mock::malformed=true;i2s_mock::reported=invalid;
  assert(!io.write(pcm,128,accepted)&&accepted==0);io.stopAndClear();++cases;}
 {reset();SystemAudioI2s io;assert(io.start16kStereo16());i2s_mock::fail="write";assert(!io.write(pcm,1,accepted)&&accepted==0);io.stopAndClear();++cases;}
 for(const char *stage:{"disable","delete"}){reset();SystemAudioI2s io;assert(io.start16kStereo16());i2s_mock::fail=stage;io.stopAndClear();
  assert(!io.healthy()&&!io.quiescent()&&i2s_mock::handle.allocated);assert(!io.start16kStereo16()&&i2s_mock::newCalls==1);++cases;
  i2s_mock::fail.clear();io.stopAndClear();assert(!i2s_mock::handle.allocated&&!io.healthy());++cases;}
 {reset();SystemAudioI2s io;gpio_mock::failAt=1;assert(!io.start16kStereo16()&&!io.healthy()&&i2s_mock::newCalls==0);
  assert(levels[40]==0&&directions[40]==GPIO_MODE_OUTPUT);++cases;}
 assert(pullupEnabledPins.empty());std::cout<<cases<<" ESP32 I2S adapter scenarios PASS; mocked IDF/GPIO, no acoustic or DMA hardware proof\n";
}
