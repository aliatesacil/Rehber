// Pin contract for the nRF9151 mainboard candidate. Not a runnable board port.
// Existing RehberV10 modem/GPS drivers must not be used with this allocation.
#ifndef REHBER_V11_COMPACT_TARGET_NRFBOARDPINS_H
#define REHBER_V11_COMPACT_TARGET_NRFBOARDPINS_H
#include <cstdint>
namespace rehber_v11 { namespace pins {
constexpr uint8_t NRF_UART_TX = 43;       // ESP32 -> U905 -> nRF pin57 RX
constexpr uint8_t NRF_UART_RX = 44;       // ESP32 <- U905 <- nRF pin56 TX
constexpr uint8_t NRF_UART_RTS = 37;      // ESP32 -> U906 -> nRF pin59 CTS
constexpr uint8_t NRF_UART_CTS = 36;      // ESP32 <- U906 <- nRF pin58 RTS
constexpr uint8_t NRF_BUCK_EN = 41;      // TPS63811 EN
constexpr uint8_t NRF_MAIN_REQ = 42;     // Main TPS22992 ON
constexpr uint8_t NRF_MAIN_PG = 47;      // Main switch gate state, not voltage
constexpr uint8_t ADC_NRF_VDD = 2;       // R19/R20 divider AFTER FB901
constexpr uint8_t IOX_RESET_N = 48;      // Direct expander reset/fault hold
constexpr uint8_t PWR_SDA = 5;
constexpr uint8_t PWR_SCL = 6;
namespace iox {
constexpr uint8_t ADDRESS = 0x20; // PCAL6416AEX1Z, ADDR tied to GND.
constexpr uint8_t NRF_GPIO_REQ = 5;
constexpr uint8_t NRF_UART_OE = 7;
constexpr uint8_t NRF_RESET_CMD = 9;
constexpr uint8_t NRF_FLOW_OE = 11;
constexpr uint8_t NRF_GPIO_PG = 15;
// Physically unused pins have no pull. Configure OUTPUT LOW in the new port.
constexpr uint16_t UNUSED_OUTPUT_LOW_MASK = (1u << 8) | (1u << 10) | (1u << 14);
}
} }

#endif // REHBER_V11_COMPACT_TARGET_NRFBOARDPINS_H
