#pragma once
#include <Arduino.h>
// Minimal VL53L1X driver for the PoC obstacle sensor: exactly the ST Ultra Lite Driver (ULD)
// steps the PoC needs - identify, wait for boot, load ST's default configuration, long distance
// mode, timing budget, inter-measurement period, start, poll data-ready over I2C, read distance
// and range status, clear the interrupt. No ROI, offset or crosstalk calibration (the cover
// window is not designed yet; see hardware/v10/research/poc-tof-engel/README.md).
//
// Why a register driver rather than a library: the project avoids third-party Arduino libraries,
// and the ULD sequence is short and documented by ST. The default configuration table and the
// register values below are taken from ST's VL53L1X ULD (STMicroelectronics, BSD-3-Clause), as
// published in the stm32duino/VL53L1X repository (src/vl53l1x_class.cpp); see the notice in
// Vl53l1x.cpp.
//
// XSHUT and GPIO1 are NOT wired (the ESP32-CAM has no free pin): the module keeps XSHUT pulled
// up, the address stays 0x29 and data-ready is polled from GPIO__TIO_HV_STATUS.
class Vl53l1x {
 public:
  static constexpr uint8_t kAddr = 0x29;   // 7-bit (0x52 / 0x53 in ST's 8-bit notation)
  static constexpr uint16_t kModelId = 0xEACC;

  enum class Mode : uint8_t { Short = 1, Long = 2 };

  // Probe + init. Returns false (and leaves the sensor alone) if nothing VL53L1X-like answers.
  bool begin(Mode mode = Mode::Long, uint16_t budgetMs = 33, uint16_t periodMs = 50);
  bool start();
  bool stop();
  bool dataReady(bool& ready);
  // Distance in mm and the raw RESULT__RANGE_STATUS register (map it with vl53l1xUldStatus()).
  bool read(uint16_t& mm, uint8_t& rangeStatusRegister);
  bool clearInterrupt();
  bool ok() const { return ok_; }
  uint16_t modelId() const { return model_; }

 private:
  bool wr8(uint16_t reg, uint8_t v);
  bool wr16(uint16_t reg, uint16_t v);
  bool wr32(uint16_t reg, uint32_t v);
  bool rd8(uint16_t reg, uint8_t& v);
  bool rd16(uint16_t reg, uint16_t& v);
  bool setMode(Mode m);
  bool setBudget(Mode m, uint16_t ms);
  bool setPeriod(uint16_t ms);
  uint8_t readyLevel_ = 1;
  uint16_t model_ = 0;
  bool ok_ = false;
};
