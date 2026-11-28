#include "BoardPins.h"
#include "VitalsHardware.h"
#include "LogicEnableHardware.h"
namespace {
bool vitalsInitialized=false;
uint32_t vitalsMotionEpoch=1;
rehber::health::VitalReadingGate vitalsGate;
const RehberPin vitalsOutputs[]={REHBER_VITALS_LED_EN,REHBER_VITALS_RESET_RELEASE,REHBER_VITALS_IO_EN,REHBER_VITALS_LOGIC_EN};
bool modeIs(RehberPin p,uint32_t mode) {
 if(!__HAL_RCC_GPIOE_IS_CLK_ENABLED())return false;
 const unsigned bit=__builtin_ctz(unsigned(p.mask));
 return ((p.port->MODER>>(2*bit))&3U)==mode &&
  ((p.port->PUPDR>>(2*bit))&3U)==GPIO_NOPULL &&
  (mode!=GPIO_MODE_OUTPUT_PP || !(p.port->OTYPER&p.mask));
}
bool low(RehberPin p) {
 return modeIs(p,GPIO_MODE_OUTPUT_PP) && !(p.port->ODR&p.mask) && HAL_GPIO_ReadPin(p.port,p.mask)==GPIO_PIN_RESET;
}
}
rehber::health::VitalReadingGate& Rehber_VitalsGate(){return vitalsGate;}
extern "C" void Rehber_VitalsInvalidateReading(void){vitalsGate.invalidate();}
extern "C" uint32_t Rehber_VitalsMotionEpoch(void){return vitalsMotionEpoch;}
extern "C" void Rehber_VitalsInvalidate(void){vitalsGate.invalidate();if(vitalsMotionEpoch<UINT32_MAX)++vitalsMotionEpoch;}
extern "C" bool Rehber_VitalsPinsBegin(void){
 if(__get_IPSR()!=0||vitalsInitialized)return false;
 vitalsGate.qualify(false);
 __HAL_RCC_GPIOE_CLK_ENABLE();
 // Preload every output low before changing modes. Attempt all, then verify all.
 for(auto p:vitalsOutputs)HAL_GPIO_WritePin(p.port,p.mask,GPIO_PIN_RESET);
 GPIO_InitTypeDef cfg={};cfg.Mode=GPIO_MODE_OUTPUT_PP;cfg.Pull=GPIO_NOPULL;cfg.Speed=GPIO_SPEED_FREQ_LOW;
 for(auto p:vitalsOutputs){cfg.Pin=p.mask;HAL_GPIO_Init(p.port,&cfg);}
 cfg.Pin=REHBER_VITALS_MFIO.mask;cfg.Mode=GPIO_MODE_INPUT;HAL_GPIO_Init(REHBER_VITALS_MFIO.port,&cfg);
 bool ok=modeIs(REHBER_VITALS_MFIO,GPIO_MODE_INPUT);
 for(auto p:vitalsOutputs)ok=low(p)&&ok;
 vitalsInitialized=ok;return ok;
}
extern "C" bool Rehber_VitalsLedOff(void){
 if(__get_IPSR()!=0||!vitalsInitialized)return false;
 Rehber_VitalsInvalidate();
 // Acknowledge OFF only with output-mode, latch and pad-level checks.
 // Do not repair pin modes during a live session after corruption.
 HAL_GPIO_WritePin(REHBER_VITALS_LED_EN.port,REHBER_VITALS_LED_EN.mask,GPIO_PIN_RESET);
 return low(REHBER_VITALS_LED_EN);
}

extern "C" bool Rehber_VitalsMotionPinsReady(void){
 if(__get_IPSR()!=0||!vitalsInitialized)return false;
 const RehberPin motionPins[]={REHBER_VITALS_LOGIC_EN,REHBER_VITALS_IO_EN};
 for(auto p:motionPins)
  if(!modeIs(p,GPIO_MODE_OUTPUT_PP)||!(p.port->ODR&p.mask)||HAL_GPIO_ReadPin(p.port,p.mask)!=GPIO_PIN_SET)return false;
 return true;
}

extern "C" bool Rehber_HealthAdcPinsReady(void){
 if(__get_IPSR()!=0||!vitalsInitialized||!__HAL_RCC_GPIOA_IS_CLK_ENABLED())return false;
 const RehberPin pins[]={REHBER_VITALS_LOGIC_SENSE,REHBER_VITALS_LED_SENSE};
 for(auto p:pins){
  const unsigned bit=__builtin_ctz(unsigned(p.mask));
  if(((p.port->MODER>>(2*bit))&3U)!=GPIO_MODE_ANALOG||((p.port->PUPDR>>(2*bit))&3U)!=GPIO_NOPULL)return false;
 }
 return true;
}

extern "C" bool Rehber_VitalsStartupReady(void){
 if(__get_IPSR()!=0||!vitalsInitialized)return false;
 for(auto p:vitalsOutputs)if(!low(p))return false;
 return modeIs(REHBER_VITALS_MFIO,GPIO_MODE_INPUT);
}

extern "C" bool Rehber_VitalsIsolate(void){
 if(__get_IPSR()!=0)return false;
 // Invalidate before touching a pin, even if the adapter is not initialized.
 Rehber_VitalsInvalidate();
 if(!vitalsInitialized||!__HAL_RCC_GPIOE_IS_CLK_ENABLED())return false;
 // Attempt each early OFF request, even if another output is corrupt/stuck.
 HAL_GPIO_WritePin(REHBER_VITALS_LED_EN.port,REHBER_VITALS_LED_EN.mask,GPIO_PIN_RESET);
 HAL_GPIO_WritePin(REHBER_VITALS_IO_EN.port,REHBER_VITALS_IO_EN.mask,GPIO_PIN_RESET);
 HAL_GPIO_WritePin(REHBER_VITALS_RESET_RELEASE.port,REHBER_VITALS_RESET_RELEASE.mask,GPIO_PIN_RESET);
 const bool led=low(REHBER_VITALS_LED_EN),oe=low(REHBER_VITALS_IO_EN),reset=low(REHBER_VITALS_RESET_RELEASE);
 if(!oe)return false; // Do not reconfigure MFIO behind an unconfirmed isolator.
 GPIO_InitTypeDef cfg={};cfg.Pin=REHBER_VITALS_MFIO.mask;cfg.Mode=GPIO_MODE_INPUT;cfg.Pull=GPIO_NOPULL;cfg.Speed=GPIO_SPEED_FREQ_LOW;
 HAL_GPIO_Init(REHBER_VITALS_MFIO.port,&cfg);
 const bool mfio=modeIs(REHBER_VITALS_MFIO,GPIO_MODE_INPUT);
 // Do not remove the logic-enable request until all isolation prerequisites
 // read back correctly. Failed isolation keeps the PRE lease in the controller.
 if(!(led&&reset&&mfio))return false;
 // MFIO reconfiguration must not make an earlier GPIO check stale.
 if(!low(REHBER_VITALS_LED_EN)||!low(REHBER_VITALS_IO_EN)||!low(REHBER_VITALS_RESET_RELEASE)||!modeIs(REHBER_VITALS_MFIO,GPIO_MODE_INPUT))return false;
 HAL_GPIO_WritePin(REHBER_VITALS_LOGIC_EN.port,REHBER_VITALS_LOGIC_EN.mask,GPIO_PIN_RESET);
 return low(REHBER_VITALS_LOGIC_EN)&&low(REHBER_VITALS_LED_EN)&&low(REHBER_VITALS_IO_EN)&&low(REHBER_VITALS_RESET_RELEASE)&&modeIs(REHBER_VITALS_MFIO,GPIO_MODE_INPUT);
}

static bool highRequest(RehberPin p){return modeIs(p,GPIO_MODE_OUTPUT_PP)&&(p.port->ODR&p.mask)&&HAL_GPIO_ReadPin(p.port,p.mask)==GPIO_PIN_SET;}
bool Rehber_LogicPinsMatch(rehber::health::LogicPinState state){
 using rehber::health::LogicPinState;
 if(__get_IPSR()!=0||!vitalsInitialized||!low(REHBER_VITALS_LED_EN)||!low(REHBER_VITALS_RESET_RELEASE)||!modeIs(REHBER_VITALS_MFIO,GPIO_MODE_INPUT))return false;
 if(state==LogicPinState::Isolated)return low(REHBER_VITALS_LOGIC_EN)&&low(REHBER_VITALS_IO_EN);
 if(state==LogicPinState::LogicOnly)return highRequest(REHBER_VITALS_LOGIC_EN)&&low(REHBER_VITALS_IO_EN);
 if(state==LogicPinState::Interface)return highRequest(REHBER_VITALS_LOGIC_EN)&&highRequest(REHBER_VITALS_IO_EN);
 return false;
}
bool Rehber_LogicEnable(const RehberLogicEnableGrant& grant){
 using rehber::health::LogicPinState;
 if(__get_IPSR()!=0||!grant.allowed(LogicPinState::LogicOnly)||!Rehber_LogicPinsMatch(LogicPinState::Isolated))return false;
 Rehber_VitalsInvalidate();if(Rehber_VitalsMotionEpoch()==UINT32_MAX){Rehber_VitalsIsolate();return false;}HAL_GPIO_WritePin(REHBER_VITALS_LOGIC_EN.port,REHBER_VITALS_LOGIC_EN.mask,GPIO_PIN_SET);
 if(grant.allowed(LogicPinState::LogicOnly)&&Rehber_LogicPinsMatch(LogicPinState::LogicOnly))return true;
 Rehber_VitalsIsolate();return false;
}
bool Rehber_InterfaceEnable(const RehberLogicEnableGrant& grant){
 using rehber::health::LogicPinState;
 if(__get_IPSR()!=0||!grant.allowed(LogicPinState::Interface)||!Rehber_LogicPinsMatch(LogicPinState::LogicOnly))return false;
 Rehber_VitalsInvalidate();if(Rehber_VitalsMotionEpoch()==UINT32_MAX){Rehber_VitalsIsolate();return false;}HAL_GPIO_WritePin(REHBER_VITALS_IO_EN.port,REHBER_VITALS_IO_EN.mask,GPIO_PIN_SET);
 if(grant.allowed(LogicPinState::Interface)&&Rehber_LogicPinsMatch(LogicPinState::Interface))return true;
 Rehber_VitalsIsolate();return false;
}
