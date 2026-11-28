#pragma once
#include <cstdint>
// Matches servo-camera-circuit native U201 WLCSP90 pin-net export.
// This new fork initializes the allocation; physical pin/waveform operation remains unverified.
namespace rehber::lid::board {
struct Pin { char port;uint8_t bit;const char* ball;const char* net; };
constexpr Pin pwm{'B',4,"C11","LID_PWM_RAW"}; // TIM3_CH1 AF2, separate from TIM1 XCLK/TIM4 haptics
constexpr Pin regulator{'B',3,"D10","LID_REG_REQ"};
constexpr Pin run{'B',5,"D12","LID_RUN_REQ"};
constexpr Pin armClock{'C',10,"E7","LID_ARM_CLK"};
constexpr Pin heartbeat{'C',11,"A3","LID_WDI"}; // Falling edge needed; do not generate independently of valid foreground work.
constexpr Pin healthy{'C',12,"B4","LID_HEALTH_N"}; // High=all open-drain sources released, LOW during idle/startup is normal.
constexpr Pin latchQ{'D',2,"A5","LID_LATCH_Q"};
constexpr Pin edge{'C',3,"G13","LID_EDGE_OK"}; // NC loop high=closed; open/broken low
constexpr Pin current{'C',0,"F14","ADC_LID_CURRENT"}; // ADC1_IN1
constexpr Pin regulatorSense{'C',1,"G15","ADC_LID_REG"}; // ADC1_IN2
constexpr Pin postSense{'C',2,"F12","ADC_LID_POST"}; // ADC1_IN3
constexpr Pin adcEnable{'C',5,"G9","LID_ADC_EN"};
constexpr Pin stop{'D',15,"G3","BUTTON_STOP"}; // Preserved original active-low button
constexpr Pin scl{'G',14,"A9","PWR_SCL"}; // Preserved sole shared power I2C1
constexpr Pin sda{'G',13,"C9","PWR_SDA"};
constexpr Pin allocation[]{pwm,regulator,run,armClock,heartbeat,healthy,latchQ,edge,current,regulatorSense,postSense,adcEnable};
constexpr bool unique(){for(unsigned i=0;i<12;i++)for(unsigned j=i+1;j<12;j++)if(allocation[i].port==allocation[j].port&&allocation[i].bit==allocation[j].bit)return false;return true;}
static_assert(unique());
constexpr float currentAdcVPerA=20.f*.05f/(2.f+10000.f/1000000.f);
constexpr float railAdcGain=1.f/(2.f+100000.f/1000000.f);
constexpr float electricalTripCandidateA=80e-6f*4990.f/(20.f*.05f);
constexpr uint8_t hallI2cAddress=0x35;
// Calibrate divider loading, VREF, shunt/gain/offset and magnet angle on real hardware.
// Enable ADC isolation and wait for RC/filter settling before calling any sample valid.
}
