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
| `poc/` | PoC testleri: tuşlar, tambur, saatin çalışma akışı, yol tarifi (`walk_guide_test`, `nav_flow_test`), tuş alıştırması (`practice_flow_test`), jüri ekranı ve sabah denetimi (`sunum_test`) |
| `stubs/` | Hedef başına derleme stub'ları; genel stub'lar `stubs/generic/` |
| `placement/` | Yerleşim/geometri çözücü testleri |
| `service/` | OCR servisi HTTP sözleşme testi |
| `tubitak/` | 2204-A deney analizleri (Wilson, McNemar, Friedman…) ve Deney A yürütücüsü; fikstürler SENTETİK |

## Çalıştırma

```sh
# Hızlı Python testleri
python3 -m unittest tests/app/route_upload_test.py
python3 -m unittest tests/app/prepare_ocr_ca_test.py
python3 -m unittest tests/service/service_test.py
.tools/placement-python/bin/python -m unittest tests/service/scene_test.py tests/service/framing_test.py   # yapay zekâ tarifi + kadraj koçu

# Pillow gereken servis testi için proje sanal ortamı
.tools/placement-python/bin/python tests/service/service_test.py

# Bütün hızlı testler (servis + yardımcı firmware dahil) ve Android build
bash scripts/check.sh
```

C++ testleri hedef scriptleriyle veya doğrudan `g++` ile çalışır; örneğin:

```sh
python3 scripts/tests/test_u575_input_park.py
python3 scripts/tests/test_u575_health_adc.py
python3 scripts/tests/test_camera_byte_link.py
g++ -std=c++17 -Wall -Wextra -Werror -fsanitize=address,undefined -I. tests/media/blind_ux_and_tacton_test.cpp -o /tmp/blind_ux_test && /tmp/blind_ux_test
g++ -std=c++17 -Wall -Wextra -Werror -fsanitize=address,undefined -I. tests/media/charge_feedback_test.cpp -o /tmp/charge_fb_test && /tmp/charge_fb_test
g++ -std=c++17 -Wall -Wextra -Werror -fsanitize=address,undefined -I. tests/media/sound_alert_detector_test.cpp -o /tmp/sound_alert_test && /tmp/sound_alert_test
g++ -std=c++17 -Wall -Wextra -Werror -fsanitize=address,undefined -I. tests/media/multimodal_runtime_test.cpp -o /tmp/multimodal_test && /tmp/multimodal_test
g++ -std=c++17 -Wall -Wextra -Werror -fsanitize=address,undefined -I. tests/media/fast_read_pipeline_test.cpp -o /tmp/fast_read_test && /tmp/fast_read_test
g++ -std=c++17 -Wall -Wextra -Werror -fsanitize=address,undefined -I. tests/media/drum_motion_test.cpp -o /tmp/drum_motion_test && /tmp/drum_motion_test
g++ -std=c++17 -Wall -Wextra -Werror -fsanitize=address,undefined -I. tests/media/comfort_stack_test.cpp -o /tmp/comfort_stack_test && /tmp/comfort_stack_test
g++ -std=c++17 -Wall -Wextra -Werror -fsanitize=address,undefined -I. tests/media/daily_assist_test.cpp -o /tmp/daily_assist_test && /tmp/daily_assist_test
g++ -std=c++17 -Wall -Wextra -Werror -fsanitize=address,undefined -I. tests/media/tacton_perception_test.cpp -o /tmp/tacton_perception_test && /tmp/tacton_perception_test   # titreşim sözlüğü karışma denetimi
g++ -std=c++17 -Wall -Wextra -Werror -fsanitize=address,undefined -I. tests/media/obstacle_ranger_test.cpp -o /tmp/obstacle_ranger_test && /tmp/obstacle_ranger_test
g++ -std=c++17 -Wall -Wextra -Werror -fsanitize=address,undefined -I. tests/poc/poc_runtime_test.cpp -o /tmp/poc_runtime_test && /tmp/poc_runtime_test
.tools/placement-python/bin/python scripts/tests/benchmark_dual_reader.py --images 1500 --seed 6   # çift okuyucu: yanlış kritik sayının kulağa ulaşma oranı (gerçek Tesseract)
.tools/placement-python/bin/python scripts/tests/benchmark_fast_read.py
.tools/placement-python/bin/python tests/placement/wear_comfort_oracle.py
```

## Notlar

- Test dosyaları `../../firmware/...` biçiminde firmware kaynaklarına bağlanır.
- Yeni testler ilgili gruba, fixture'lar testin yanına konur.
- Fiziksel donanım, gerçek USB/UART/kamera ve saha testleri bu klasördeki host testleriyle kanıtlanmış sayılmaz.
