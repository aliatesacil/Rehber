#pragma once
#include <cstdint>
// ELLE DEĞİŞTİRME: scripts/hardware/v14_pins.py yazdı (kaynak: hardware/v14-anakart/pinmap.json ve yerlesim.json).
// Bacak ya da yerleşim değişince betik yeniden çalıştırılır; tests/placement/v14_pins_test.py eskimiş başlığı yakalar.
namespace rehber::poc::anakart14::pins {
constexpr uint8_t KEY_READ_N = 4;   // OKU tuşu; basılı = düşük
constexpr uint8_t KEY_STOP_N = 6;   // DUR tuşu; basılı = düşük
constexpr uint8_t CELL = 2;   // Pil ölçümü; 220 k / 100 k bölücü, çarpan 3,2
constexpr uint8_t I2C_SDA = 40;   // Titreşim sürücüsü 0x5A, hareket algılayıcısı 0x6A
constexpr uint8_t I2C_SCL = 39;   // 400 kHz
constexpr uint8_t MIC_CLK_M = 18;   // PDM saati 2,048 MHz (I2S0)
constexpr uint8_t MIC_DATA = 5;   // PDM verisi; mikrofonun L/R ucu GND
constexpr uint8_t CAM_EN = 16;   // Kamera beslemesi; yüksek = açık
constexpr uint8_t DOCK = 1;   // Ölçülür: 1,5 V altı istasyonda değil, 1,5-2,7 V şarj sürüyor, 2,7 V üstü şarj sürmüyor (dolu ya da durdu)
constexpr uint8_t LIGHT = 15;   // Okuma ışığı; yüksek = yanar
constexpr uint8_t IMU_INT = 7;   // Hareket algılayıcısının uyandırma ucu
constexpr uint8_t AMP_SD = 41;   // Ses yükselteci; yüksek = açık
constexpr uint8_t I2S_BCLK = 45;   // I2S1 saat
constexpr uint8_t I2S_LRCLK = 42;   // I2S1 kanal
constexpr uint8_t I2S_DIN = 44;   // I2S1 veri; RX deneme ucu
constexpr uint8_t GPS_RX = 43;   // Konum alıcısından gelen yazı (UART1); TX deneme ucu
constexpr uint8_t CAM_D2 = 17;   // Kamera
constexpr uint8_t CAM_D1 = 8;   // Kamera
constexpr uint8_t CAM_D3 = 3;   // Kamera
constexpr uint8_t CAM_D0 = 46;   // Kamera
constexpr uint8_t CAM_D4 = 9;   // Kamera
constexpr uint8_t CAM_PCLK_M = 10;   // Kamera
constexpr uint8_t CAM_D5 = 11;   // Kamera
constexpr uint8_t CAM_D6 = 12;   // Kamera
constexpr uint8_t CAM_XCLK_M = 13;   // Kamera
constexpr uint8_t CAM_D7 = 14;   // Kamera
constexpr uint8_t CAM_HREF = 21;   // Kamera
constexpr uint8_t CAM_VSYNC = 47;   // Kamera
constexpr uint8_t CAM_SCL = 48;   // Kamera
constexpr uint8_t CAM_SDA = 38;   // Kamera
constexpr uint8_t GPS_TX = 0;   // Konum alıcısına giden yazı, yükleme düğmesinin hattından; boşta ve uykuda yüksek kalır
constexpr uint8_t RESERVED[] = {0, 19, 20, 35, 36, 37};   // yükleme düğmesi, USB, modülün belleği; başka işe verilmez
// Hareket algılayıcısı kartta 90 derece dönük: saat ekseni = tablo x yonga ekseni.
constexpr int IMU_TURN = 90;
constexpr int8_t IMU_TO_WATCH[3][3] = {{-1, 0, 0},
                                       {0, -1, 0},
                                       {0, 0, 1}};
}
