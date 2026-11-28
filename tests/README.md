# Testler

Testler hedefe göre gruplanmıştır. C/C++ testleri çoğunlukla ilgili script tarafından derlenip çalıştırılır; Python testleri doğrudan `unittest` ile çalışır.

| Klasör | Kapsam |
|---|---|
| `stm32u575/` | STM32U575 hedefleri, HAL/flash/GPIO/USB/kamera testleri |
| `nrf/` | nRF52/nRF91, hücresel ve Zephyr hedefleri |
| `esp32/` | ESP32-S3, UART köprüsü ve kamera kaynağı testleri |
| `app/` | ESP32 uygulama, rota, modem, hücresel ayar ve Java interop testleri |
| `media/` | Kamera, ses, okuma, haptik ve sağlık sensörü testleri |
| `integration/` | Eski firmware/GNSS bütünleşik testleri |
| `poc/` | PoC tuş/tambur testleri |
| `stubs/` | Hedef başına derleme stub'ları; genel stub'lar `stubs/generic/` |
| `placement/` | Yerleşim/geometri çözücü testleri |
| `service/` | OCR servisi HTTP sözleşme testi |

## Çalıştırma

```sh
# Hızlı Python testleri
python3 -m unittest tests/app/route_upload_test.py
python3 -m unittest tests/app/prepare_ocr_ca_test.py
python3 -m unittest tests/service/service_test.py

# Pillow gereken servis testi için proje sanal ortamı
.tools/placement-python/bin/python tests/service/service_test.py

# Eski bütünleşik testler ve Android build
bash scripts/check.sh
```

C++ testleri hedef scriptleriyle çalışır; örneğin:

```sh
python3 scripts/tests/test_u575_input_park.py
python3 scripts/tests/test_u575_health_adc.py
python3 scripts/tests/test_camera_byte_link.py
```

## Notlar

- Test dosyaları `../../firmware/...` biçiminde firmware kaynaklarına bağlanır.
- Yeni testler ilgili gruba, fixture'lar testin yanına konur.
- Fiziksel donanım, gerçek USB/UART/kamera ve saha testleri bu klasördeki host testleriyle kanıtlanmış sayılmaz.
