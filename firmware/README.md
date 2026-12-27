# REHBER firmware hedefleri

Bu klasör, ürün hattına göre gruplanmış firmware kaynaklarını tutar. Ortak başlıklar kökte, hedefe özel kodlar MCU klasörlerindedir.

## Hedef matrisi

| Klasör | MCU / ortam | Ana hedefler | Durum |
|---|---|---|---|
| `esp32/` | ESP32-S3, Arduino | `RehberV10`, `RehberV11*`, `RehberKamera`, `RehberSerialBridge`, `RehberCameraBridge` | PoC ve gelişmiş hat hedefleri |
| `esp32/RehberPoc/` | ESP32 (AI-Thinker ESP32-CAM), Arduino core 3.3.2 | `RehberPoc` | v82 PoC cihaz yazılımı; derleniyor, donanımda denenmedi |
| `nrf52/` | nRF52840, Arduino | `RehberBileklik`, `RehberBileklikV03` | v0.1–v0.3 tarihsel hat |
| `nrf91/` | nRF9151, Zephyr | `RehberNrf91`, `RehberNrf91Cell`, `RehberNrf91Nav` | Modem/GNSS hedefleri |
| `stm32u575/` | STM32U575, ARM GCC | 28 adet `RehberU575*` hedefi | Kart/bring-up deneyleri |
| `health/` | Ortak C++ | Sağlık rayı, PPG, hareket, güç sırası | Ortak kütüphane |
| `haptics/` | Ortak C++ | ERM tonları ve tek motor | Ortak kütüphane |
| `mechanics/` | Ortak C++ | Kapak hareketi, servo/kamera mekaniği | Ortak kütüphane |
| `protocol/` | Ortak C++ | Kamera, nRF, rota ve çekim protokolleri | Ortak kütüphane |
| `sensors/` | Ortak C++ | TMAG3001, slider kalibrasyonu, ToF engel uyarısı (`ObstacleRanger.h`) | Ortak kütüphane |
| `system/` | Ortak C++ | Yük hakemi | Ortak kütüphane |
| `poc/` | PoC başlıkları | ESP32-CAM, tuş merdiveni ve READ+STOP akoru, servo tambur, GPS saati, PoC yürütücüsü (`PocRuntime.h`) | v68–v82 PoC |

## Derleme

- ESP32-S3 v10: `bash scripts/hardware/build_v10_firmware.sh`
- ESP32-CAM PoC: `bash scripts/firmware/build_poc.sh` (çekirdek 3.3.11, `~/.arduino15`). Öbür ESP32-CAM taslakları: `.tools/arduino-cli compile --fqbn esp32:esp32:esp32cam <klasör>`. Eski `.tools/esp32.yaml` çekirdeği `/tmp`'de arar; o klasör yeniden başlatmada silindiği için kullanmayın
- ESP32 V11 ailesi: ilgili `scripts/build_v11_*.py` veya `scripts/check_v11_*.py`
- nRF91: Zephyr/CMake; `nrf91/<hedef>/CMakeLists.txt` ve `prj.conf`
- nRF52: Arduino CLI, `Seeeduino:nrf52:xiaonRF52840`
- STM32U575: ilgili `scripts/build_u575_*.py` veya `scripts/check_v11_u575_*.py`

Ortak başlıklar `../../health`, `../../protocol` ve `../../sensors` biçiminde göreli include edilir; `stm32u575/<hedef>` derinliği korunmuştur.

## Sınırlar

Derleme ve host testleri fiziksel çalışmayı kanıtlamaz. Gerçek kamera, UART/USB, güç rayı, servo, kalibrasyon ve saha testleri ayrıca yapılmalıdır.
